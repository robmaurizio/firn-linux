// Firn: give existing application launchers the edelweiss, once per user.
// Only touches launchers still showing a stock icon (Fedora's "start-here"
// family or none set), so a custom icon someone picked is left alone.
const launchers = ["org.kde.plasma.kickoff", "org.kde.plasma.kicker", "org.kde.plasma.kickerdash"];
for (const panel of panels()) {
    for (const widget of panel.widgets()) {
        if (launchers.indexOf(widget.type) === -1) {
            continue;
        }
        widget.currentConfigGroup = ["General"];
        const icon = widget.readConfig("icon", "");
        if (icon === "" || icon.indexOf("start-here") === 0) {
            widget.writeConfig("icon", "firn-launcher");
        }
    }
}
