package com.ps3remote.app;

import android.annotation.SuppressLint;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothHidDevice;
import android.bluetooth.BluetoothHidDeviceAppQosSettings;
import android.bluetooth.BluetoothHidDeviceAppSdpSettings;
import android.bluetooth.BluetoothManager;
import android.bluetooth.BluetoothProfile;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Turns the phone into a Bluetooth keyboard + mouse using Android's
 * BluetoothHidDevice API (Android 9+, no root needed).
 *
 * The PS3 officially accepts Bluetooth keyboards and mice
 * (Settings > Accessory Settings > Manage Bluetooth Devices).
 */
@SuppressLint("MissingPermission") // permissions are requested in MainActivity before start()
public class HidManager {

    public interface Listener {
        void onStatus(String text, boolean connected);
    }

    public static final byte ID_KEYBOARD = 1;
    public static final byte ID_MOUSE = 2;

    // Keyboard (report 1) + 3-button mouse with wheel (report 2)
    private static final int[] DESCRIPTOR_INTS = {
            // ---- Keyboard ----
            0x05, 0x01, 0x09, 0x06, 0xA1, 0x01, 0x85, ID_KEYBOARD,
            0x05, 0x07, 0x19, 0xE0, 0x29, 0xE7, 0x15, 0x00, 0x25, 0x01,
            0x75, 0x01, 0x95, 0x08, 0x81, 0x02,             // modifiers
            0x95, 0x01, 0x75, 0x08, 0x81, 0x01,             // reserved
            0x95, 0x05, 0x75, 0x01, 0x05, 0x08, 0x19, 0x01, 0x29, 0x05, 0x91, 0x02, // LEDs
            0x95, 0x01, 0x75, 0x03, 0x91, 0x01,             // LED padding
            0x95, 0x06, 0x75, 0x08, 0x15, 0x00, 0x25, 0x65,
            0x05, 0x07, 0x19, 0x00, 0x29, 0x65, 0x81, 0x00, // 6 keys
            0xC0,
            // ---- Mouse ----
            0x05, 0x01, 0x09, 0x02, 0xA1, 0x01, 0x85, ID_MOUSE,
            0x09, 0x01, 0xA1, 0x00,
            0x05, 0x09, 0x19, 0x01, 0x29, 0x03, 0x15, 0x00, 0x25, 0x01,
            0x95, 0x03, 0x75, 0x01, 0x81, 0x02,             // 3 buttons
            0x95, 0x01, 0x75, 0x05, 0x81, 0x01,             // padding
            0x05, 0x01, 0x09, 0x30, 0x09, 0x31, 0x09, 0x38,
            0x15, 0x81, 0x25, 0x7F, 0x75, 0x08, 0x95, 0x03, 0x81, 0x06, // X, Y, wheel
            0xC0, 0xC0
    };

    private static HidManager instance;

    public static synchronized HidManager get(Context c) {
        if (instance == null) instance = new HidManager(c.getApplicationContext());
        return instance;
    }

    private final Context ctx;
    private final BluetoothAdapter adapter;
    private final SharedPreferences prefs;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final ExecutorService sender = Executors.newSingleThreadExecutor();

    private BluetoothHidDevice hid;
    private BluetoothDevice host;
    private boolean registered;
    private Listener listener;

    // keyboard state, so several keys can be held at once
    private int modifiers = 0;
    private final int[] keys = new int[6];
    private int mouseButtons = 0;

    private HidManager(Context ctx) {
        this.ctx = ctx;
        BluetoothManager bm = (BluetoothManager) ctx.getSystemService(Context.BLUETOOTH_SERVICE);
        this.adapter = bm == null ? null : bm.getAdapter();
        this.prefs = ctx.getSharedPreferences("ps3remote", Context.MODE_PRIVATE);
    }

    public void setListener(Listener l) {
        listener = l;
        publishStatus();
    }

    public BluetoothAdapter adapter() { return adapter; }

    public boolean isConnected() { return host != null; }

    public boolean isRegistered() { return registered; }

    /** The name the PS3 will show in its scan list. */
    public String phoneName() {
        try { return adapter == null ? "?" : adapter.getName(); } catch (Exception e) { return "?"; }
    }

    public void start() {
        if (adapter == null) { status("This phone has no Bluetooth", false); return; }
        if (!adapter.isEnabled()) { status("Turn Bluetooth on", false); return; }
        if (hid != null) { publishStatus(); return; }
        status("Starting Bluetooth remote…", false);
        adapter.getProfileProxy(ctx, new BluetoothProfile.ServiceListener() {
            @Override public void onServiceConnected(int profile, BluetoothProfile proxy) {
                hid = (BluetoothHidDevice) proxy;
                register();
            }
            @Override public void onServiceDisconnected(int profile) {
                hid = null; registered = false; host = null;
                status("Bluetooth service stopped", false);
            }
        }, BluetoothProfile.HID_DEVICE);
        // Some phones silently refuse Bluetooth keyboard mode – tell the user instead of hanging.
        main.postDelayed(() -> {
            if (!registered) status("Keyboard mode did not start. Turn Bluetooth off and on, close other "
                    + "Bluetooth keyboard/mouse apps, then reopen this app.", false);
        }, 8000);
    }

    private void register() {
        byte[] descriptor = new byte[DESCRIPTOR_INTS.length];
        for (int i = 0; i < descriptor.length; i++) descriptor[i] = (byte) DESCRIPTOR_INTS[i];
        BluetoothHidDeviceAppSdpSettings sdp = new BluetoothHidDeviceAppSdpSettings(
                "PS3 Phone Remote", "Keyboard and mouse", "PS3 Phone Remote",
                BluetoothHidDevice.SUBCLASS1_COMBO, descriptor);
        BluetoothHidDeviceAppQosSettings qos = new BluetoothHidDeviceAppQosSettings(
                BluetoothHidDeviceAppQosSettings.SERVICE_BEST_EFFORT, 800, 9, 0, 11250,
                BluetoothHidDeviceAppQosSettings.MAX);
        boolean ok = hid.registerApp(sdp, null, qos, sender, callback);
        if (!ok) status("Could not start remote. Close other keyboard/mouse apps and retry.", false);
    }

    public void stop() {
        if (hid != null) {
            try { hid.unregisterApp(); } catch (Exception ignored) { }
            adapter.closeProfileProxy(BluetoothProfile.HID_DEVICE, hid);
        }
        hid = null; registered = false; host = null;
    }

    /** Connect to a PS3 the phone is already paired with. */
    public void connect(BluetoothDevice device) {
        if (hid == null || !registered) { status("Remote not ready yet", false); return; }
        status("Connecting to " + nameOf(device) + "…", false);
        if (!hid.connect(device)) status("Could not connect to " + nameOf(device)
                + ". Pair from the PS3 menu first (see Help).", false);
    }

    /** Pair (if needed) then connect – used by the phone-side "Find PS3" scan. */
    public void pairAndConnect(BluetoothDevice device) {
        if (device.getBondState() == BluetoothDevice.BOND_BONDED) { connect(device); return; }
        status("Pairing with " + nameOf(device) + "… accept the request on both screens", false);
        pendingPair = device;
        device.createBond();
    }

    private BluetoothDevice pendingPair;

    /** Called by MainActivity when a bond finishes. */
    public void onBonded(BluetoothDevice device) {
        if (pendingPair != null && pendingPair.equals(device)) {
            pendingPair = null;
            connect(device);
        }
    }

    private final BluetoothHidDevice.Callback callback = new BluetoothHidDevice.Callback() {
        @Override public void onAppStatusChanged(BluetoothDevice pluggedDevice, boolean reg) {
            registered = reg;
            if (!reg) { host = null; status("Remote stopped", false); return; }
            status("Ready. On the PS3 your phone shows as “" + phoneName() + "”.", false);
            // auto-reconnect to the last PS3 we used
            String last = prefs.getString("last_host", null);
            if (pluggedDevice != null) {
                hid.connect(pluggedDevice);
            } else if (last != null && BluetoothAdapter.checkBluetoothAddress(last)) {
                BluetoothDevice d = adapter.getRemoteDevice(last);
                if (d.getBondState() == BluetoothDevice.BOND_BONDED) {
                    status("Reconnecting to " + nameOf(d) + "…", false);
                    hid.connect(d);
                }
            }
        }

        @Override public void onConnectionStateChanged(BluetoothDevice device, int state) {
            if (state == BluetoothProfile.STATE_CONNECTED) {
                host = device;
                prefs.edit().putString("last_host", device.getAddress()).apply();
                status("Connected to " + nameOf(device), true);
            } else if (state == BluetoothProfile.STATE_CONNECTING) {
                status("Connecting to " + nameOf(device) + "…", false);
            } else if (state == BluetoothProfile.STATE_DISCONNECTED) {
                if (host == null || host.equals(device)) {
                    host = null;
                    status("Disconnected. Tap “Connect to PS3” to retry.", false);
                }
            }
        }

        @Override public void onGetReport(BluetoothDevice device, byte type, byte id, int bufferSize) {
            byte[] empty = new byte[id == ID_MOUSE ? 4 : 8];
            hid.replyReport(device, type, id, empty);
        }

        @Override public void onSetReport(BluetoothDevice device, byte type, byte id, byte[] data) {
            // keyboard LEDs etc. – just acknowledge
            hid.reportError(device, BluetoothHidDevice.ERROR_RSP_SUCCESS);
        }
    };

    // ------------------------------------------------------------------ keyboard

    public void keyDown(int usage) {
        if (isModifier(usage)) {
            modifiers |= 1 << (usage - 0xE0);
        } else {
            for (int k : keys) if (k == usage) { sendKeyboard(); return; }
            for (int i = 0; i < keys.length; i++) if (keys[i] == 0) { keys[i] = usage; break; }
        }
        sendKeyboard();
    }

    public void keyUp(int usage) {
        if (isModifier(usage)) {
            modifiers &= ~(1 << (usage - 0xE0));
        } else {
            for (int i = 0; i < keys.length; i++) if (keys[i] == usage) keys[i] = 0;
        }
        sendKeyboard();
    }

    /** Press and release a key (with optional shift) – used for typing text. */
    public void tap(int usage, boolean shift) {
        sender.execute(() -> {
            sendRaw(ID_KEYBOARD, new byte[]{(byte) (shift ? 0x02 : 0), 0, (byte) usage, 0, 0, 0, 0, 0});
            sleep(15);
            sendRaw(ID_KEYBOARD, new byte[8]);
            sleep(15);
        });
    }

    public void typeText(String text) {
        for (int i = 0; i < text.length(); i++) {
            int[] k = KeyMap.forChar(text.charAt(i));
            if (k != null) tap(k[0], k[1] == 1);
        }
    }

    private static boolean isModifier(int usage) { return usage >= 0xE0 && usage <= 0xE7; }

    private void sendKeyboard() {
        byte[] r = new byte[8];
        r[0] = (byte) modifiers;
        for (int i = 0; i < 6; i++) r[2 + i] = (byte) keys[i];
        sender.execute(() -> sendRaw(ID_KEYBOARD, r));
    }

    // ------------------------------------------------------------------ mouse

    public void mouseMove(int dx, int dy, int wheel) {
        // split big moves into several reports (each axis is limited to -127..127)
        while (dx != 0 || dy != 0 || wheel != 0) {
            int x = clamp(dx), y = clamp(dy), w = clamp(wheel);
            dx -= x; dy -= y; wheel -= w;
            byte[] r = {(byte) mouseButtons, (byte) x, (byte) y, (byte) w};
            sender.execute(() -> sendRaw(ID_MOUSE, r));
        }
    }

    public void mouseButton(int bit, boolean down) {
        if (down) mouseButtons |= bit; else mouseButtons &= ~bit;
        byte[] r = {(byte) mouseButtons, 0, 0, 0};
        sender.execute(() -> sendRaw(ID_MOUSE, r));
    }

    public void click(int bit) {
        mouseButton(bit, true);
        sender.execute(() -> sleep(30));
        mouseButton(bit, false);
    }

    private static int clamp(int v) { return Math.max(-127, Math.min(127, v)); }

    // ------------------------------------------------------------------ helpers

    private void sendRaw(byte id, byte[] data) {
        BluetoothHidDevice h = hid;
        BluetoothDevice d = host;
        if (h == null || d == null) return;
        try { h.sendReport(d, id, data); } catch (Exception ignored) { }
    }

    private static void sleep(long ms) {
        try { Thread.sleep(ms); } catch (InterruptedException ignored) { }
    }

    private String nameOf(BluetoothDevice d) {
        String n = null;
        try { n = d.getName(); } catch (Exception ignored) { }
        return n == null || n.isEmpty() ? d.getAddress() : n;
    }

    private String lastText = "Starting…";
    private boolean lastConnected = false;

    private void status(String text, boolean connected) {
        lastText = text;
        lastConnected = connected;
        publishStatus();
    }

    private void publishStatus() {
        final String t = lastText;
        final boolean c = lastConnected;
        main.post(() -> { if (listener != null) listener.onStatus(t, c); });
    }
}
