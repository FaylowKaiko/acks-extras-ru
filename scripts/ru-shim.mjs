/**
 * ACKS II — Extras: Russian localization shim.
 *
 * The original module calls Foundry's {{selectOptions}} helper without
 * `localize=true` in a number of places.  Those option labels are then printed
 * verbatim, so a normal language file cannot reach them.  This shim makes the
 * helper localize option labels while Russian is active.  `game.i18n.localize`
 * returns its input unchanged when no translation exists, so unknown labels
 * (item names, printed data, codes) are left alone.
 *
 * It also covers {{formInput}} and {{formGroup}} fields built from DataModel
 * choices.  The original module is not modified.
 */
const MODULE_ID = "acks-extras-ru";

function isEnabled() {
  try {
    return game.settings.get(MODULE_ID, "localizeSelects") !== false;
  } catch {
    return true;
  }
}

function localizeHash(options) {
  if (!options || !isEnabled()) return options;
  options.hash ??= {};
  // Only fill in the default.  An explicit localize=false is intentional
  // (usually user data or item names) and is left untouched.
  if (options.hash.localize === undefined) options.hash.localize = true;
  return options;
}

function installHelperShims() {
  if (game.i18n?.lang !== "ru") return;
  const helpers = globalThis.Handlebars?.helpers;
  if (!helpers) return;

  for (const name of ["selectOptions", "formInput", "formGroup", "formField"]) {
    const original = helpers[name];
    if (typeof original !== "function" || original.__acksExtrasRu) continue;
    const wrapped = function (choices, options) {
      return original.call(this, choices, localizeHash(options));
    };
    wrapped.__acksExtrasRu = true;
    try {
      helpers[name] = wrapped;
    } catch (err) {
      console.warn(`${MODULE_ID} | could not wrap Handlebars helper "${name}"`, err);
    }
  }
}

Hooks.once("init", () => {
  game.settings.register(MODULE_ID, "localizeSelects", {
    name: "Переводить выпадающие списки",
    hint: "Подписи в выпадающих списках, которые оригинальный модуль выводит без локализации. Если выключить, часть списков останется на английском.",
    scope: "client",
    config: true,
    type: Boolean,
    default: true,
  });
});

Hooks.once("i18nInit", installHelperShims);
Hooks.once("setup", installHelperShims);
