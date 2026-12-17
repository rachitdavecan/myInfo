package com.ps3remote.app;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.IntentFilter;
import android.widget.ArrayAdapter;
import android.widget.FrameLayout;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.text.Html;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

@SuppressLint("MissingPermission")
public class MainActivity extends Activity {

    private static final int REQ_PERMS = 1, REQ_ENABLE_BT = 2, REQ_LOCATION = 3;
    private boolean locationAsked;

    private HidManager hid;
    private TextView status;
    private View[] panels;
    private Button[] tabs;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        setContentView(R.layout.activity_main);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        hid = HidManager.get(this);
        status = findViewById(R.id.status);

        panels = new View[]{findViewById(R.id.panelPad), findViewById(R.id.panelMouse),
                findViewById(R.id.panelType), findViewById(R.id.panelHelp)};
        tabs = new Button[]{findViewById(R.id.tabPad), findViewById(R.id.tabMouse),
                findViewById(R.id.tabType), findViewById(R.id.tabHelp)};
        for (int i = 0; i < tabs.length; i++) {
            final int idx = i;
            tabs[i].setOnClickListener(v -> showPanel(idx));
        }
        ((FrameLayout) findViewById(R.id.panelPad)).addView(ControllerPanel.build(this));
        showPanel(0);

        wireButtons((ViewGroup) findViewById(android.R.id.content));

        findViewById(R.id.btnVisible).setOnClickListener(v -> makeDiscoverable());
        findViewById(R.id.btnFind).setOnClickListener(v -> findPs3());

        IntentFilter f = new IntentFilter(BluetoothDevice.ACTION_FOUND);
        f.addAction(BluetoothAdapter.ACTION_DISCOVERY_FINISHED);
        f.addAction(BluetoothDevice.ACTION_BOND_STATE_CHANGED);
        f.addAction(BluetoothAdapter.ACTION_STATE_CHANGED);
        registerReceiver(btReceiver, f);

        EditText box = findViewById(R.id.typeBox);
        Runnable send = () -> {
            String t = box.getText().toString();
            if (t.isEmpty()) return;
            if (!hid.isConnected()) { toast("Not connected to the PS3 yet"); return; }
            hid.typeText(t);
            box.setText("");
        };
        findViewById(R.id.btnSend).setOnClickListener(v -> send.run());
        box.setOnEditorActionListener((v, actionId, e) -> {
            if (actionId == EditorInfo.IME_ACTION_SEND) { send.run(); return true; }
            return false;
        });

        tabs[3].setOnClickListener(v -> {
            ((TextView) findViewById(R.id.helpText)).setText(Html.fromHtml(helpText(), Html.FROM_HTML_MODE_LEGACY));
            showPanel(3);
        });

        hid.setListener((text, connected) -> {
            status.setText((connected ? "🟢  " : "⚪  ") + text);
            status.setBackgroundColor(connected ? 0xFF14532D : 0xFF0B0B0D);
        });

        ensurePermissionsThenStart();
    }

    @Override protected void onDestroy() {
        super.onDestroy();
        try { unregisterReceiver(btReceiver); } catch (Exception ignored) { }
        if (isFinishing()) hid.stop();
    }

    // ---------------------------------------------------------------- buttons

    /** Every view tagged "key:0xNN" acts as a keyboard key, "mouse:N" as a mouse button. */
    @SuppressLint("ClickableViewAccessibility")
    private void wireButtons(ViewGroup root) {
        for (int i = 0; i < root.getChildCount(); i++) {
            View v = root.getChildAt(i);
            if (v instanceof ViewGroup) wireButtons((ViewGroup) v);
            Object tag = v.getTag();
            if (!(tag instanceof String)) continue;
            String s = (String) tag;
            if (s.equals("ps")) {
                v.setOnClickListener(x -> toast("The PS button can't be sent from a phone (PS3 limit). "
                        + "Use the console's power button to quit a game."));
            } else if (s.startsWith("key:")) {
                int code = Integer.decode(s.substring(4));
                v.setOnTouchListener((view, e) -> handlePress(view, e, () -> hid.keyDown(code), () -> hid.keyUp(code)));
            } else if (s.startsWith("mouse:")) {
                int bit = Integer.parseInt(s.substring(6));
                v.setOnTouchListener((view, e) -> handlePress(view, e,
                        () -> hid.mouseButton(bit, true), () -> hid.mouseButton(bit, false)));
            }
        }
    }

    private boolean handlePress(View v, MotionEvent e, Runnable down, Runnable up) {
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                v.setPressed(true);
                v.performHapticFeedback(android.view.HapticFeedbackConstants.VIRTUAL_KEY);
                if (!hid.isConnected()) toast("Not connected to the PS3 yet");
                down.run();
                return true;
            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_CANCEL:
                v.setPressed(false);
                up.run();
                return true;
        }
        return true;
    }

    private void showPanel(int idx) {
        for (int i = 0; i < panels.length; i++) {
            panels[i].setVisibility(i == idx ? View.VISIBLE : View.GONE);
            tabs[i].setAlpha(i == idx ? 1f : 0.55f);
        }
    }

    // ---------------------------------------------------------------- bluetooth setup

    private void ensurePermissionsThenStart() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            String[] perms = {Manifest.permission.BLUETOOTH_CONNECT, Manifest.permission.BLUETOOTH_ADVERTISE,
                    Manifest.permission.BLUETOOTH_SCAN};
            List<String> missing = new ArrayList<>();
            for (String p : perms) if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) missing.add(p);
            if (!missing.isEmpty()) { requestPermissions(missing.toArray(new String[0]), REQ_PERMS); return; }
        }
        else if (!locationAsked && checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
            // Android 11 and older need location permission to scan; not fatal if refused
            requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION}, REQ_LOCATION);
            return;
        }
        BluetoothAdapter a = hid.adapter();
        if (a != null && !a.isEnabled()) {
            startActivityForResult(new Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE), REQ_ENABLE_BT);
            return;
        }
        hid.start();
    }

    @Override public void onRequestPermissionsResult(int code, String[] perms, int[] results) {
        super.onRequestPermissionsResult(code, perms, results);
        if (code == REQ_LOCATION) {
            locationAsked = true;
            BluetoothAdapter a = hid.adapter();
            if (a != null && !a.isEnabled()) startActivityForResult(new Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE), REQ_ENABLE_BT);
            else hid.start();
            return;
        }
        for (int r : results) {
            if (r != PackageManager.PERMISSION_GRANTED) {
                status.setText("Bluetooth permission is needed. Allow “Nearby devices” in app settings.");
                return;
            }
        }
        ensurePermissionsThenStart();
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        if (code == REQ_ENABLE_BT) {
            if (result == RESULT_OK) hid.start();
            else status.setText("Bluetooth must be on to control the PS3.");
        }
    }

    private void makeDiscoverable() {
        Intent i = new Intent(BluetoothAdapter.ACTION_REQUEST_DISCOVERABLE);
        i.putExtra(BluetoothAdapter.EXTRA_DISCOVERABLE_DURATION, 300);
        startActivity(i);
        toast("Now on the PS3: Register New Device → Start Scanning");
    }

    // ---------------------------------------------------------------- phone-side scan

    private final List<BluetoothDevice> found = new ArrayList<>();
    private ArrayAdapter<String> foundAdapter;
    private AlertDialog findDialog;

    /** Lists paired devices + scans for nearby ones; tapping one pairs and connects. */
    private void findPs3() {
        BluetoothAdapter a = hid.adapter();
        if (a == null || !a.isEnabled()) { ensurePermissionsThenStart(); return; }
        if (!hid.isRegistered()) { toast("Keyboard mode isn't ready yet – wait for the status bar"); }
        found.clear();
        foundAdapter = new ArrayAdapter<>(this, android.R.layout.simple_list_item_1);
        Set<BluetoothDevice> bonded = a.getBondedDevices();
        if (bonded != null) for (BluetoothDevice d : bonded) addFound(d);
        findDialog = new AlertDialog.Builder(this)
                .setTitle("Tap your PS3  (scanning…)")
                .setAdapter(foundAdapter, (dlg, which) -> {
                    a.cancelDiscovery();
                    hid.pairAndConnect(found.get(which));
                })
                .setNegativeButton("Close", (dlg, w) -> a.cancelDiscovery())
                .show();
        findDialog.setOnDismissListener(dlg -> a.cancelDiscovery());
        a.cancelDiscovery();
        if (!a.startDiscovery()) toast("Scan could not start. Allow “Nearby devices” permission.");
    }

    private void addFound(BluetoothDevice d) {
        if (foundAdapter == null) return;
        for (BluetoothDevice x : found) if (x.getAddress().equals(d.getAddress())) return;
        String n = d.getName();
        boolean ps3 = n != null && n.toUpperCase().contains("PLAYSTATION");
        String label = (ps3 ? "🎮 " : "") + (n == null ? "Unknown device" : n) + "\n" + d.getAddress()
                + (d.getBondState() == BluetoothDevice.BOND_BONDED ? "   (paired)" : "");
        if (ps3) { found.add(0, d); foundAdapter.insert(label, 0); }
        else { found.add(d); foundAdapter.add(label); }
    }

    private final BroadcastReceiver btReceiver = new BroadcastReceiver() {
        @Override public void onReceive(Context c, Intent i) {
            String action = i.getAction();
            if (BluetoothDevice.ACTION_FOUND.equals(action)) {
                BluetoothDevice d = i.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE);
                if (d != null) addFound(d);
            } else if (BluetoothAdapter.ACTION_DISCOVERY_FINISHED.equals(action)) {
                if (findDialog != null && findDialog.isShowing())
                    findDialog.setTitle(found.isEmpty() ? "Nothing found – see Help" : "Tap your PS3");
            } else if (BluetoothDevice.ACTION_BOND_STATE_CHANGED.equals(action)) {
                BluetoothDevice d = i.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE);
                int st = i.getIntExtra(BluetoothDevice.EXTRA_BOND_STATE, -1);
                if (d != null && st == BluetoothDevice.BOND_BONDED) hid.onBonded(d);
                if (d != null && st == BluetoothDevice.BOND_NONE) toast("Pairing was not completed");
            } else if (BluetoothAdapter.ACTION_STATE_CHANGED.equals(action)) {
                if (i.getIntExtra(BluetoothAdapter.EXTRA_STATE, -1) == BluetoothAdapter.STATE_ON) hid.start();
            }
        }
    };

    private void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_SHORT).show(); }

    private String helpText() {
        return "<h3>Your phone's name on the PS3</h3>"
            + "When the PS3 scans, your phone appears as <b>“" + hid.phoneName() + "”</b> "
            + "(its Bluetooth name), <u>not</u> “PS3 Phone Remote”. It may also appear as an unnamed device.<br><br>"
            + "<h3>Pairing – way 1 (from the PS3)</h3>"
            + "You need to press buttons on the PS3 once to get to this screen. Easiest: plug <b>any USB keyboard</b> "
            + "into the PS3 (arrows move, Enter selects, Esc goes back).<br>"
            + "1. Open this app first and wait until the top bar says <b>Ready</b>.<br>"
            + "2. Tap <b>Visible</b> and allow it (phone is visible for 5 minutes).<br>"
            + "3. PS3: <b>Settings → Accessory Settings → Manage Bluetooth Devices → Register New Device → Start Scanning</b>.<br>"
            + "4. Pick your phone's name from the list. Accept the pairing request on the phone; "
            + "if the PS3 asks for a code, type the number shown on the phone.<br><br>"
            + "<h3>Pairing – way 2 (from the phone)</h3>"
            + "1. Put the PS3 on the <b>Register New Device</b> screen (step 3 above).<br>"
            + "2. Tap <b>Find PS3</b> in the app. If <b>PLAYSTATION(R)3</b> appears, tap it and accept the requests.<br>"
            + "The PS3 usually hides itself, so it's normal if it doesn't show here – use way 1.<br><br>"
            + "<h3>If nothing works</h3>"
            + "• Top bar says “Keyboard mode did not start” → turn phone Bluetooth off/on, close other keyboard/mouse apps, reopen.<br>"
            + "• On the phone: Settings → Connections → Bluetooth → forget any old “PLAYSTATION” entry, then try again.<br>"
            + "• Restart the PS3 and keep the phone within 2–3 metres.<br>"
            + "• If the PS3 still never lists your phone, the PS3 is rejecting this phone model as a keyboard. "
            + "That is a PS3 restriction the app can't get around without root – a USB PS3 controller is then the only fix.<br><br>"
            + "<h3>Buttons</h3>"
            + "D-pad / left stick = arrows · ✕ = Enter · ◯ = Esc (back) · △ = F1 · □ = F2<br>"
            + "L1/R1 = Page Up/Down · L2/R2 = Home/End · SELECT = Tab · START = Space<br>"
            + "Right stick = mouse pointer (tap it to click)<br><br>"
            + "<h3>Limits</h3>"
            + "Works in the PS3 menus, video apps, Blu-ray/DVD, music, photos, web browser and for typing. "
            + "<b>Most games will not respond</b> – games only accept real Sony controllers. "
            + "The <b>PS button</b> can't be sent.";
    }
}
