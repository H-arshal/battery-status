# Charging Notifier - Windows Battery Charging Alert

A lightweight system tray application that shows you notifications whenever your charger is plugged in or unplugged. Perfect for laptops with hidden taskbars!

## Features

✅ **Instant Notifications** - Get alerted immediately when charger connects/disconnects  
✅ **System Tray** - Runs silently in background, takes almost no resources  
✅ **Battery Monitoring** - Shows current battery percentage in tray icon  
✅ **Smart Alerts**:
   - 🔌 Notification when charger plugged in
   - 🔋 Notification when charger unplugged  
   - ⚠️ Warning when battery drops below 20%
   - ✓ Alert when battery reaches 80% (on charger)  

✅ **Dynamic Tray Icon** - Color changes based on battery status:
   - 🟢 Green: Charging or battery good
   - 🟠 Orange: Battery medium (50-79%)
   - 🔴 Red: Battery low (<20%)

✅ **Auto-Start** - Can be configured to start automatically on Windows boot  
✅ **Toggle Notifications** - Turn alerts on/off without closing the app  
✅ **Lightweight** - ~20MB, uses <1% CPU

---

## Quick Start (3 Steps)

### Step 1: Install Python
If you don't have Python installed:
- Download from: https://www.python.org/downloads/
- **Important:** Check the box "Add Python to PATH" during installation

### Step 2: Build the Application
1. Extract all files to a folder
2. Double-click **build.bat** and wait for it to complete
3. This will create **charging_notifier.exe**

### Step 3: Run It
- Double-click **charging_notifier.exe**
- You should see a battery icon in your system tray (bottom right)
- That's it! It's now monitoring your charging status

---

## Setup Auto-Start (Optional)

To make it start automatically every time Windows boots:

1. Build the application (see Step 2 above)
2. Double-click **setup_autostart.bat**
3. A shortcut will be created in your Startup folder
4. Next time you boot, it will start automatically

---

## How to Use

### Tray Icon
- **Hover over icon** to see battery percentage and charging status
- **Right-click icon** for menu options

### Menu Options
- **Battery Status** - Shows current percentage and charging state
- **✓ Notifications ON/OFF** - Toggle alerts without closing the app
- **Exit** - Close the application

### Notifications
When something changes, you'll see a toast notification in the bottom-right:

```
🔌 Charging Connected
Charger plugged in

🔋 Charging Disconnected  
Charger unplugged

⚠️ Battery Low
Battery at 15% - Consider charging!

✓ Battery Full
Battery at 80% - Unplug charger to save battery
```

---

## Files Explained

| File | Purpose |
|------|---------|
| `charging_notifier.py` | Main application source code (Python) |
| `build.bat` | Automated build script - creates the .exe |
| `setup_autostart.bat` | Adds the app to Windows Startup |
| `requirements.txt` | Lists Python packages needed |
| `README.md` | This file |

---

## Troubleshooting

### "Python is not installed or not in PATH"
- Install Python from https://www.python.org
- **During installation, make sure to check "Add Python to PATH"**
- Restart Command Prompt/PowerShell after installing

### "charging_notifier.exe not found after build.bat"
- Make sure build.bat completed without errors
- Check the console output for any error messages
- Try running build.bat again

### Notifications not showing
- Right-click tray icon → check if "✓ Notifications ON" is enabled
- Make sure Windows notifications are enabled in Settings
- Try rebooting the app

### App not starting on boot
- Run setup_autostart.bat
- Check if file exists: `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Charging Notifier.lnk`

### Still not working?
- Open Command Prompt in the folder
- Run: `python charging_notifier.py`
- This will show any error messages

---

## Advanced: Running from Python Directly

If you prefer to run directly without building an EXE:

```bash
pip install -r requirements.txt
python charging_notifier.py
```

---

## What Data Does It Collect?

**None.** This app only reads your local battery status from Windows. It doesn't:
- Send data anywhere
- Connect to the internet
- Store any information
- Require an account

It's completely private and offline.

---

## System Requirements

- **Windows 7 or later** (Windows 10/11 recommended)
- **Python 3.7+** (if running from source)
- **~20MB disk space** (for the .exe)

---

## Tips & Tricks

**Disable notifications at night:**
- Right-click tray icon
- Click "Notifications OFF"
- Re-enable in the morning

**Check battery from tray:**
- Hover your mouse over the battery icon in the tray
- See current percentage and charging status

**Optimize battery life:**
- The app will alert you when battery reaches 80% while charging
- Unplug at this point to extend battery lifespan
- This is healthier for lithium batteries

---

## License

Free to use and modify for personal use.

---

## Questions?

This is a simple utility - no external dependencies or cloud services.
Just Python + PyQt5 + psutil reading Windows battery API.

Feel free to modify the source code (charging_notifier.py) to suit your needs!
