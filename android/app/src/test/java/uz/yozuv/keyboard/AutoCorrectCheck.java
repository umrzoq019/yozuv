package uz.yozuv.keyboard;

/** Run by tests/test_android.py: the rules for Backspace and retyping. */
public class AutoCorrectCheck {
    private static void same(Object got, Object want) {
        if (want == null ? got != null : !want.equals(got)) throw new AssertionError(got + " != " + want);
    }

    public static void main(String[] args) {
        AutoCorrect a = new AutoCorrect();
        same(a.correction("shahar", ""), "şahar");
        same(AutoCorrect.isSure("shahar"), true);
        same(AutoCorrect.isSure("show"), false);
        a.corrected(0, "shahar", "şahar");
        a.takenBack(0, "shahar");                              // Backspace: it stays, also when it grows
        same(a.correction("shaharlik", ""), null);
        same(a.correction("shahar", "shaharlik "), "şahar");    // elsewhere
        a.erasedTo(5);                                         // a typo fix: corrected again
        same(a.correction("shaharlik", ""), "şaharlik");
        a.reset();
        a.corrected(0, "shahar", "şahar");
        a.erasedTo(0);                                         // ş deleted, "sh" typed again
        same(a.correction("shahar", ""), null);
        same(a.correction("shirin", ""), "şirin");             // another word there
    }
}
