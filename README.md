# Radio Scraper
 
A desktop app that shows which shortwave radio broadcasts are **on air right
now** and lets you quickly open a station's stream page.
 
This is a hobby project for learning how to parse CSV files, design a simple
architecture and build a GUI. It is written in Python with PySide6.
 

## Screenshot
 
![Radio Scraper main window with callouts for search, language filter, ON AIR NOW toggle and table columns](docs/main_window.png)
 
- Filter by **station name**, **language** or both.
- Turn on **ON AIR NOW** to see only broadcasts running at this moment.
  The table updates itself every minute.
- **Sort** by any column by clicking its header.
- **Double-click** a broadcast to open its stream page in your browser.
- All schedule times are in **UTC**. The header shows UTC and your local time.
- The schedule **updates automatically** in the background when a newer
  version is available.

## Download
 
Downloads will soon be available on the [Releases](../../releases) page.
 
> [!NOTE]
> The app is not code-signed yet. Windows **Smart App Control** blocks unsigned
> apps, so Radio Scraper will not start on computers where it is turned on.
> Code signing is planned.
 
## Running from source
 
Requirements: [uv](https://docs.astral.sh/uv/). It installs the right Python
version itself. Run all commands from the repository root.
 
```bash
git clone https://github.com/Ros-turo/RadioScrapper.git
cd RadioScrapper
uv sync
uv run python -m radioscraper
```
 
## Building an executable
 
```bash
uv run pyside6-deploy -c pysidedeploy.spec
```
 
The executable (`.exe` on Windows, `.bin` on Linux) is created in the
repository root. You can only build for the system you are on: a Windows
`.exe` needs Windows.
 
## Want to help?
 
This is a hobby project and I will be happy to hear your ideas on how to
improve it. Found a bug or have a suggestion?
[Open an issue](../../issues).
 
## Roadmap
 
- [ ] Code signing (for Smart App Control)
- [ ] Filtering by frequency
 
## Data source
 
Broadcast schedules come from the **EiBi** shortwave schedules compiled by
Eike Bierwirth and published free of charge at
[eibispace.de](http://www.eibispace.de/). This project is not affiliated
with EiBi.
 
## License
 
Radio Scraper is released under the [MIT License](LICENSE).
 
The app uses [PySide6 / Qt](https://www.qt.io/qt-for-python), which is
licensed under the GNU LGPL v3.

## Support 
If you like the app, you can [buy me a coffee](https://buymeacoffee.com/rosturo).