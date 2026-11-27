/**
 * Dynamic time-based greeting utility for VORA Dashboard.
 * 
 * Schedule:
 *   - 5:00 AM – 11:59 AM: "Good morning"
 *   - 12:00 PM – 4:59 PM: "Good afternoon"
 *   - 5:00 PM – 8:59 PM:  "Good evening"
 *   - 9:00 PM – 4:59 AM:  "Good night"
 */

import { useState, useEffect } from "react";

/**
 * Returns the greeting string based on the given Date or current local browser time.
 */
export function getTimeGreeting(date: Date = new Date()): string {
    const hour = date.getHours();

    if (hour >= 5 && hour < 12) {
        return "Good morning";
    }
    if (hour >= 12 && hour < 17) {
        return "Good afternoon";
    }
    if (hour >= 17 && hour < 21) {
        return "Good evening";
    }
    return "Good night";
}

/**
 * React hook that returns the current time-based greeting and automatically
 * updates when:
 * 1. The component mounts (initial page load).
 * 2. The user returns to the dashboard or tab (window focus / visibilitychange).
 * 3. The time boundary crosses while the dashboard remains open (periodic interval).
 * 
 * Safely cleans up all listeners and intervals upon unmount.
 */
export function useDynamicGreeting(intervalMs: number = 30000): string {
    const [greeting, setGreeting] = useState<string>(() => getTimeGreeting());

    useEffect(() => {
        // Synchronize with current local browser time on mount
        setGreeting(getTimeGreeting());

        const handleUpdate = () => {
            setGreeting(getTimeGreeting());
        };

        // Update when user returns to dashboard / switches back to the tab
        window.addEventListener("focus", handleUpdate);
        document.addEventListener("visibilitychange", handleUpdate);

        // Periodically check so greeting rolls over at time boundaries without page refresh
        const timerId = setInterval(handleUpdate, intervalMs);

        return () => {
            window.removeEventListener("focus", handleUpdate);
            document.removeEventListener("visibilitychange", handleUpdate);
            clearInterval(timerId);
        };
    }, [intervalMs]);

    return greeting;
}
