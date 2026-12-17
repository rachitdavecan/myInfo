package com.ps3remote.app;

/** USB HID keyboard usage codes (US layout). */
public final class KeyMap {
    private KeyMap() { }

    public static final int ENTER = 0x28, ESC = 0x29, BACKSPACE = 0x2A, TAB = 0x2B, SPACE = 0x2C;
    public static final int RIGHT = 0x4F, LEFT = 0x50, DOWN = 0x51, UP = 0x52;

    private static final String UNSHIFTED = "-=[]\\;'`,./";
    private static final String SHIFTED   = "_+{}|:\"~<>?";
    private static final int[] SYMBOL_CODES = {0x2D, 0x2E, 0x2F, 0x30, 0x31, 0x33, 0x34, 0x35, 0x36, 0x37, 0x38};
    private static final String SHIFT_DIGITS = "!@#$%^&*()";

    /** @return {usage, shift(0/1)} or null if the character can't be typed. */
    public static int[] forChar(char c) {
        if (c >= 'a' && c <= 'z') return new int[]{0x04 + (c - 'a'), 0};
        if (c >= 'A' && c <= 'Z') return new int[]{0x04 + (c - 'A'), 1};
        if (c >= '1' && c <= '9') return new int[]{0x1E + (c - '1'), 0};
        if (c == '0') return new int[]{0x27, 0};
        if (c == ' ') return new int[]{SPACE, 0};
        if (c == '\n') return new int[]{ENTER, 0};
        if (c == '\t') return new int[]{TAB, 0};
        int i = SHIFT_DIGITS.indexOf(c);
        if (i >= 0) return new int[]{i == 9 ? 0x27 : 0x1E + i, 1};
        i = UNSHIFTED.indexOf(c);
        if (i >= 0) return new int[]{SYMBOL_CODES[i], 0};
        i = SHIFTED.indexOf(c);
        if (i >= 0) return new int[]{SYMBOL_CODES[i], 1};
        return null;
    }
}
