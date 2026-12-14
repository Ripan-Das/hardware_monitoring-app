# Windows Hardware Monitor

A compact, always-on-top, semi-transparent desktop overlay. It refreshes CPU, RAM, system-drive, network, battery, and (when Windows makes it available) temperature information every second.

## Run on Windows

```powershell
py -m pip install -r requirements.txt
py app.py
```

The overlay can be dragged to any screen position. Right-click it, press `Ctrl+Q`, or press `Esc` to close it.

> Temperature sensors are not normally exposed by Windows itself. They show as `N/A` unless a compatible sensor provider makes them available to `psutil`.
