package com.ps3remote.app;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.view.MotionEvent;
import android.view.View;

/** Analog stick: reports x/y in -1..1, and a tap (press + release without moving). */
public class JoystickView extends View {

    public interface Listener {
        void onMove(float x, float y);
        void onTap();
    }

    private final Paint base = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint ring = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint knob = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint label = new Paint(Paint.ANTI_ALIAS_FLAG);
    private float kx, ky;           // knob offset in px
    private boolean moved;
    private long downTime;
    private final String text;
    private Listener listener;

    public JoystickView(Context c, String text) {
        super(c);
        this.text = text;
        base.setColor(0xFF0B0B0D);
        ring.setColor(0xFF3A3A40);
        ring.setStyle(Paint.Style.STROKE);
        ring.setStrokeWidth(3 * getResources().getDisplayMetrics().density);
        knob.setColor(0xFF2A2A30);
        label.setColor(0x88FFFFFF);
        label.setTextAlign(Paint.Align.CENTER);
        label.setTextSize(11 * getResources().getDisplayMetrics().scaledDensity);
    }

    public void setListener(Listener l) { listener = l; }

    private float radius() { return Math.min(getWidth(), getHeight()) / 2f - 4; }

    @Override protected void onDraw(Canvas c) {
        float cx = getWidth() / 2f, cy = getHeight() / 2f, r = radius();
        c.drawCircle(cx, cy, r, base);
        c.drawCircle(cx, cy, r, ring);
        float kr = r * 0.55f;
        knob.setColor(isPressed() ? 0xFF4FC3F7 : 0xFF2A2A30);
        c.drawCircle(cx + kx, cy + ky, kr, knob);
        c.drawCircle(cx + kx, cy + ky, kr * 0.8f, ring);
        c.drawText(text, cx + kx, cy + ky + label.getTextSize() / 3, label);
    }

    // the stick is "floating": movement is measured from where the finger first touched
    private float startX, startY;

    @Override public boolean onTouchEvent(MotionEvent e) {
        float max = radius() * 0.6f;
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                moved = false;
                downTime = e.getEventTime();
                startX = e.getX();
                startY = e.getY();
                setPressed(true);
                invalidate();
                return true;
            case MotionEvent.ACTION_MOVE: {
                float dx = e.getX() - startX, dy = e.getY() - startY;
                float len = (float) Math.hypot(dx, dy);
                if (len > 12) moved = true;
                if (len > max) { dx = dx / len * max; dy = dy / len * max; }
                kx = dx; ky = dy;
                if (listener != null) listener.onMove(dx / max, dy / max);
                invalidate();
                return true;
            }
            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_CANCEL:
                setPressed(false);
                kx = ky = 0;
                if (listener != null) {
                    listener.onMove(0, 0);
                    if (!moved && e.getEventTime() - downTime < 250
                            && e.getActionMasked() == MotionEvent.ACTION_UP) listener.onTap();
                }
                invalidate();
                performClick();
                return true;
        }
        return super.onTouchEvent(e);
    }

    @Override public boolean performClick() { return super.performClick(); }
}
