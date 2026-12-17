// (inhale) What the menu leaves out on this fork's game.
import { useMenu, useRows } from "inhale/settings-host/store";
import type { SettingsHostRow } from "inhale/settings-host";

const SAVE = ["save"];
const NONE: string[] = [];
const shown = (rows: readonly (SettingsHostRow | null)[]): boolean => rows[0]?.shown === true;

/** Whether the game saves when asked (the power menu's Save, and Restart's and Quit's "Save and ..."): while its Save
 *  row is there and shown. Not on this fork's game, which has no such request and hides that row
 *  (game/crates/api/src/kirby.rs HIDDEN). The row is read only while the menu is open: closed, it reads nothing. */
export function useSaves(): boolean {
  return useRows(useMenu().menuOpen ? SAVE : NONE, shown);
}
