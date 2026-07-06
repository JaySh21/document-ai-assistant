import { useEffect, useState } from "react";

/**
 * Manages dark mode state and toggles the `dark` class on <html>, which
 * Tailwind's `darkMode: "class"` strategy relies on.
 *
 * Note: state lives in memory only (no localStorage), since browser storage
 * APIs are not reliably available in every hosting context this app might
 * run in. It defaults to the user's OS-level preference on first load.
 */
export function useDarkMode() {
  const [isDark, setIsDark] = useState(
    () => window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false
  );

  useEffect(() => {
    const root = document.documentElement;
    if (isDark) {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
  }, [isDark]);

  return [isDark, setIsDark];
}
