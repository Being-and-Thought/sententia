// Opens the welcome page once, when the extension is first installed (not on updates).
chrome.runtime.onInstalled.addListener((details) => {
  if (details.reason !== chrome.runtime.OnInstalledReason.INSTALL) return;
  chrome.tabs.create({ url: chrome.runtime.getURL("welcome.html") })
    .catch((e: unknown) => console.error("Sententia: could not open the welcome page", e));
});
