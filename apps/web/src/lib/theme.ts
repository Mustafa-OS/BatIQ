/** Shared by the server layout (inline boot script) and the client theme toggle. */
export const THEME_KEY = "bq-theme";

/** Runs before first paint: marks JS as available and applies a saved theme choice. */
export const BOOT_SCRIPT = `document.documentElement.classList.add("js");try{var t=localStorage.getItem("${THEME_KEY}");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}`;
