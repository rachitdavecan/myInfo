package com.ps3remote.app;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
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

    private static final int REQ_PERMS = 1, REQ_ENABLE_BT = 2;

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
        showPanel(0);

        wireButtons((ViewGroup) findViewById(android.R.id.content));

        findViewById(R.id.btnVisible).setOnClickListener(v -> makeDiscoverable());
        findViewById(R.id.btnConnect).setOnClickListener(v -> pickPs3());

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

        ((TextView) findViewById(R.id.helpText)).setText(Html.fromHtml(HELP, Html.FROM_HTML_MODE_LEGACY));

        hid.setListener((text, connected) -> {
            status.setText((connected ? "🟢  " : "⚪  ") + text);
            status.setBackgroundColor(connected ? 0xFF14532D : 0xFF1F2937);
        });

        ensurePermissionsThenStart();
    }

    @Override protected void onDestroy() {
        super.onDestroy();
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
            if (s.startsWith("key:")) {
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
            String[] perms = {Manifest.permission.BLUETOOTH_CONNECT, Manifest.permission.BLUETOOTH_ADVERTISE};
            List<String> missing = new ArrayList<>();
            for (String p : perms) if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) missing.add(p);
            if (!missing.isEmpty()) { requestPermissions(missing.toArray(new String[0]), REQ_PERMS); return; }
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

    private void pickPs3() {
        BluetoothAdapter a = hid.adapter();
        if (a == null || !a.isEnabled()) { ensurePermissionsThenStart(); return; }
        Set<BluetoothDevice> bonded = a.getBondedDevices();
        if (bonded == null || bonded.isEmpty()) {
            new AlertDialog.Builder(this).setTitle("No paired PS3")
                    .setMessage("Pair once from the PS3 first. Open the Help tab for the steps.")
                    .setPositiveButton("OK", null).show();
            return;
        }
        List<BluetoothDevice> list = new ArrayList<>(bonded);
        String[] names = new String[list.size()];
        for (int i = 0; i < names.length; i++) {
            String n = list.get(i).getName();
            names[i] = (n == null ? "Unknown" : n) + "\n" + list.get(i).getAddress();
        }
        new AlertDialog.Builder(this).setTitle("Choose your PS3")
                .setItems(names, (d, which) -> hid.connect(list.get(which)))
                .show();
    }

    private void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_SHORT).show(); }

    private static final String HELP =
            "<h3>How it works</h3>"
            + "This app makes your phone look like a <b>Bluetooth keyboard + mouse</b>. "
            + "The PS3 supports those officially, so no root is needed.<br><br>"
            + "<h3>First-time pairing (do this once)</h3>"
            + "To reach the PS3 pairing screen you need to press buttons on the PS3 one time. "
            + "Easiest way: plug <b>any USB keyboard</b> (or a borrowed controller) into the PS3.<br><br>"
            + "1. On the PS3 go to <b>Settings → Accessory Settings → Manage Bluetooth Devices → Register New Device</b>.<br>"
            + "2. On the phone tap <b>Make visible to PS3</b> and allow it.<br>"
            + "3. On the PS3 choose <b>Start Scanning</b>, then pick this phone from the list.<br>"
            + "4. Accept the pairing request / passcode on the phone (and type it on the PS3 if asked).<br>"
            + "5. The status bar turns green. You can unplug the USB keyboard now.<br><br>"
            + "<h3>Every time after</h3>"
            + "Turn on the PS3, open this app — it reconnects by itself. If not, tap <b>Connect to PS3</b>.<br><br>"
            + "<h3>Buttons</h3>"
            + "▲▼◀▶ = arrow keys (move in the menu)<br>"
            + "✕ OK = Enter<br>"
            + "◯ Back = Esc<br>"
            + "<b>Type</b> tab = type text (search, passwords, web)<br>"
            + "<b>Mouse</b> tab = pointer for the PS3 web browser<br><br>"
            + "<h3>Important limits</h3>"
            + "• Works for the <b>PS3 menus (XMB)</b>, video apps, Blu-ray/DVD, music, photos, web browser and typing.<br>"
            + "• <b>Most games will NOT respond</b> — games only listen to real controllers. "
            + "The PS3 does not let a phone pretend to be a DualShock 3 without special hardware.<br>"
            + "• The <b>PS button</b> can't be sent. To quit a game, use the PS3 power button or a controller.<br>"
            + "• For playing games, a cheap wired USB PS3 controller is the reliable fix.";
}
