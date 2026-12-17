// A button on the game's pause menu that opens the Inhale menu (the Insert menu).
import { pauseMenu } from "inhale/game";
import { t } from "inhale/i18n";
import settings, { changed } from "inhale/settings";
import { changed as menuChanged, open } from "inhale/settings-host";

let label = t("Inhale Options");
const button = pauseMenu.addButton({ label });
button.pressed.on(() => open());
// (Debug's Developer page: the button hidden or shown, at once)
const show = () => button.setVisible(settings.get("pause_menu_button") === true);
show();
changed.on("pause_menu_button", show);
// (the player's change of Menu language: a setting's, which `changed` says)
menuChanged.on(() => {
  const now = t("Inhale Options");
  if (now !== label) button.setLabel((label = now));
});
