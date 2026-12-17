package com.ps3remote.app;

import android.content.Context;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.StateListDrawable;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * Builds a DualShock-style layout. Each button carries a tag "key:0xNN"
 * (keyboard key it sends) which MainActivity wires up.
 *
 * Mapping (PS3 treats the phone as a keyboard):
 *   D-pad / left stick = arrow keys, ✕ = Enter, ◯ = Esc, △ = F1, □ = F2,
 *   L1 = Page Up, R1 = Page Down, L2 = Home, R2 = End,
 *   SELECT = Tab, START = Space, right stick = mouse pointer (tap it = click).
 */
public final class ControllerPanel {
    private ControllerPanel() { }

    public static final int TRIANGLE = 0x3A /* F1 */, SQUARE = 0x3B /* F2 */;
    public static final int L1 = 0x4B, R1 = 0x4E, L2 = 0x4A, R2 = 0x4D, SELECT = 0x2B, START = 0x2C;

    public static View build(Context c) {
        LinearLayout root = new LinearLayout(c);
        root.setOrientation(LinearLayout.HORIZONTAL);
        root.setGravity(Gravity.CENTER_VERTICAL);
        root.setBackgroundColor(0xFF15161A);
        root.setPadding(dp(c, 12), dp(c, 6), dp(c, 12), dp(c, 6));

        // ---------- left: L2 L1 + D-pad
        LinearLayout left = column(c);
        left.addView(row(c, shoulder(c, "L2", L2), shoulder(c, "L1", L1)));
        left.addView(space(c, 1, 10));
        int d = 56;
        left.addView(row(c, space(c, d, d), dpad(c, "▲", KeyMap.UP), space(c, d, d)));
        left.addView(row(c, dpad(c, "◀", KeyMap.LEFT), space(c, d, d), dpad(c, "▶", KeyMap.RIGHT)));
        left.addView(row(c, space(c, d, d), dpad(c, "▼", KeyMap.DOWN), space(c, d, d)));

        // ---------- center: SELECT PS START + sticks
        LinearLayout center = column(c);
        center.addView(row(c, pill(c, "SELECT", SELECT), psButton(c), pill(c, "START", START)));
        center.addView(space(c, 1, 14));
        JoystickView ls = new JoystickView(c, "L");
        JoystickView rs = new JoystickView(c, "R  mouse");
        int s = 128;
        LinearLayout sticks = row(c, ls, space(c, 24, 1), rs);
        ls.setLayoutParams(new LinearLayout.LayoutParams(dp(c, s), dp(c, s)));
        rs.setLayoutParams(new LinearLayout.LayoutParams(dp(c, s), dp(c, s)));
        center.addView(sticks);
        wireLeftStick(c, ls);
        wireRightStick(c, rs);

        // ---------- right: R1 R2 + face buttons
        LinearLayout right = column(c);
        right.addView(row(c, shoulder(c, "R1", R1), shoulder(c, "R2", R2)));
        right.addView(space(c, 1, 10));
        int f = 58;
        right.addView(row(c, space(c, f, f), face(c, "△", 0xFF3EC9A7, TRIANGLE), space(c, f, f)));
        right.addView(row(c, face(c, "□", 0xFFE991C9, SQUARE), space(c, f, f), face(c, "◯", 0xFFFF5A5F, KeyMap.ESC)));
        right.addView(row(c, space(c, f, f), face(c, "✕", 0xFF6FA8FF, KeyMap.ENTER), space(c, f, f)));

        root.addView(left, new LinearLayout.LayoutParams(0, -2, 1));
        root.addView(center, new LinearLayout.LayoutParams(0, -2, 1.3f));
        root.addView(right, new LinearLayout.LayoutParams(0, -2, 1));
        return root;
    }

    // ------------------------------------------------------------ sticks

    /** Left stick acts like the D-pad: holds arrow keys while pushed. */
    private static void wireLeftStick(Context c, JoystickView v) {
        HidManager hid = HidManager.get(c);
        boolean[] held = new boolean[4]; // up, down, left, right
        int[] codes = {KeyMap.UP, KeyMap.DOWN, KeyMap.LEFT, KeyMap.RIGHT};
        v.setListener(new JoystickView.Listener() {
            @Override public void onMove(float x, float y) {
                boolean[] want = {y < -0.5f, y > 0.5f, x < -0.5f, x > 0.5f};
                for (int i = 0; i < 4; i++) {
                    if (want[i] && !held[i]) hid.keyDown(codes[i]);
                    if (!want[i] && held[i]) hid.keyUp(codes[i]);
                    held[i] = want[i];
                }
            }
            @Override public void onTap() { }
        });
    }

    /** Right stick moves the mouse pointer (PS3 web browser). Tap = click. */
    private static void wireRightStick(Context c, JoystickView v) {
        HidManager hid = HidManager.get(c);
        Handler h = new Handler(Looper.getMainLooper());
        float[] pos = new float[2];
        Runnable loop = new Runnable() {
            @Override public void run() {
                float x = pos[0], y = pos[1];
                if (Math.abs(x) > 0.08f || Math.abs(y) > 0.08f) {
                    // quadratic curve: precise when slightly pushed, fast when fully pushed
                    hid.mouseMove(Math.round(x * Math.abs(x) * 22), Math.round(y * Math.abs(y) * 22), 0);
                    h.postDelayed(this, 16);
                }
            }
        };
        v.setListener(new JoystickView.Listener() {
            @Override public void onMove(float x, float y) {
                boolean wasIdle = Math.abs(pos[0]) <= 0.08f && Math.abs(pos[1]) <= 0.08f;
                pos[0] = x; pos[1] = y;
                if (wasIdle) { h.removeCallbacks(loop); h.post(loop); }
            }
            @Override public void onTap() { hid.click(1); }
        });
    }

    // ------------------------------------------------------------ buttons

    private static TextView button(Context c, String text, int key, int wDp, int hDp, Drawable bg, int color, int sizeSp) {
        TextView t = new TextView(c);
        t.setText(text);
        t.setTextColor(color);
        t.setTextSize(sizeSp);
        t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setGravity(Gravity.CENTER);
        t.setBackground(bg);
        t.setTag(key == 0 ? "ps" : "key:0x" + Integer.toHexString(key));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(c, wDp), dp(c, hDp));
        lp.setMargins(dp(c, 3), dp(c, 3), dp(c, 3), dp(c, 3));
        t.setLayoutParams(lp);
        return t;
    }

    private static TextView face(Context c, String sym, int color, int key) {
        return button(c, sym, key, 58, 58, bg(c, 0xFF0B0B0D, true), color, 26);
    }

    private static TextView dpad(Context c, String sym, int key) {
        return button(c, sym, key, 56, 56, bg(c, 0xFF2A2A30, false), 0xFFD0D0D8, 22);
    }

    private static TextView shoulder(Context c, String text, int key) {
        return button(c, text, key, 84, 40, bg(c, 0xFF2A2A30, false), 0xFFFFFFFF, 15);
    }

    private static TextView pill(Context c, String text, int key) {
        return button(c, text, key, 74, 30, bg(c, 0xFF2A2A30, false), 0xFFB0B0B8, 11);
    }

    private static TextView psButton(Context c) {
        return button(c, "PS", 0, 50, 50, bg(c, 0xFF0B0B0D, true), 0xFFFFFFFF, 14);
    }

    private static Drawable bg(Context c, int color, boolean oval) {
        StateListDrawable s = new StateListDrawable();
        s.addState(new int[]{android.R.attr.state_pressed}, shape(c, 0xFF4FC3F7, oval));
        s.addState(new int[]{}, shape(c, color, oval));
        return s;
    }

    private static GradientDrawable shape(Context c, int color, boolean oval) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setStroke(dp(c, 2), 0xFF3A3A40);
        if (oval) g.setShape(GradientDrawable.OVAL); else g.setCornerRadius(dp(c, 12));
        return g;
    }

    // ------------------------------------------------------------ layout helpers

    private static LinearLayout column(Context c) {
        LinearLayout l = new LinearLayout(c);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setGravity(Gravity.CENTER_HORIZONTAL);
        return l;
    }

    private static LinearLayout row(Context c, View... views) {
        LinearLayout l = new LinearLayout(c);
        l.setOrientation(LinearLayout.HORIZONTAL);
        l.setGravity(Gravity.CENTER);
        for (View v : views) l.addView(v);
        return l;
    }

    private static View space(Context c, int wDp, int hDp) {
        View v = new View(c);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(dp(c, wDp), dp(c, hDp));
        lp.setMargins(dp(c, 3), dp(c, 3), dp(c, 3), dp(c, 3));
        v.setLayoutParams(lp);
        return v;
    }

    static int dp(Context c, int v) {
        return Math.round(v * c.getResources().getDisplayMetrics().density);
    }
}
