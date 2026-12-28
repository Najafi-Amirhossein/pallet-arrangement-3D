<div align="center">

# 📦 Pallet Arrangement 3D

**Assign pallets to vehicles and arrange them in 3D with constraint programming.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![OR-Tools](https://img.shields.io/badge/OR--Tools-CP--SAT-4285F4?logo=google&logoColor=white)](https://developers.google.com/optimization)
[![Plotly](https://img.shields.io/badge/Plotly-3D-3F4F75?logo=plotly&logoColor=white)](https://plotly.com/python/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

<img src="demo.gif" alt="Interactive 3D view of pallets loaded in a vehicle" width="600">

</div>

## Overview

Given a list of pallets, a fleet of vehicles and a set of locations, this project decides which vehicle carries each pallet and exactly where the pallet sits. It uses the [OR-Tools](https://developers.google.com/optimization) CP-SAT solver to keep the number of stops low and the load balanced, then shows each loaded vehicle as an interactive 3D plot.

## Features

- **3D loading:** pallets never overlap, stay inside the vehicle and can be rotated by 90°.
- **Stacking rules:** up to two layers, and only on a pallet of the same type, footprint and orientation.
- **Weight limits:** each vehicle's maximum load is respected.
- **Load balancing:** the center of gravity is kept close to the center of the vehicle.
- **Fewer stops:** pallets that share sources and destinations are grouped together.
- **Two ways to run:** a command-line script or a desktop app that accepts CSV and Excel files.
- **Ready-to-use output:** JSON, Excel and interactive HTML plots.

## Installation

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Najafi-Amirhossein/pallet-arrangement-3D.git
cd pallet-arrangement-3D
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt openpyxl
```

The desktop app also needs Tkinter. It is usually bundled with Python; on Debian or Ubuntu, install it with `sudo apt install python3-tk`.

## Usage

Run these commands from the repository root.

### Command line

```bash
python "pallet arrangement 3D.py"
```

This reads the sample files in `Data/`, solves for up to 120 seconds, saves the results and opens the plots in your browser.

### Desktop app

```bash
python "pallet arrangement 3D app.py"
```

Select the pallet, vehicle and location files, then click **Run Optimization**. The app solves for up to 30 seconds.

> [!WARNING]
> Each run overwrites `result.json` and `result.xlsx`, and deletes everything in `Plot/` before saving new plots.

## Input files

Dimensions and weights must be integers. Use the same units in all files.

**`Data/Pallet.csv`** has one row per pallet:

| uuid | source | type | weight | X | Y | Z | destination |
|---|---|---|---|---|---|---|---|
| Pallet 1 | Source 1 | FP5 | 10 | 2 | 3 | 3 | Destination 1 |

**`Data/Vehicle.csv`** has one row per vehicle:

| uuid | type | X | Y | Z | weight_limit | cost |
|---|---|---|---|---|---|---|
| Vehicle 1 | Treili | 4 | 12 | 5 | 150 | 5 |

**`Data/location.csv`** has one row per source or destination:

| uuid | lat | lon |
|---|---|---|
| Source 1 | 35.64791825 | 51.06608626 |

`X`, `Y` and `Z` are length, width and height. Pallets whose type contains `FP` are never stacked on another pallet.

## Output

| File | Contents |
|---|---|
| `result.json` | Position, layer, size and rotation of every pallet, plus the stops of each vehicle |
| `result.xlsx` | Pallets grouped by vehicle, source and destination, with visit order (Persian column headers) |
| `Plot/*.html` | One interactive 3D plot per used vehicle; hover over a pallet for its details |

Example entry from `result.json`:

```json
{
  "pallet_id": "Pallet 8",
  "x_val": 0,
  "y_val": 8,
  "length": 2,
  "width": 2,
  "height": 2,
  "weight": 5,
  "count": 1,
  "type": "GP5",
  "source": "Source 2",
  "destination": "Destination 2",
  "rotated": false
}
```

## How it works

For each combination of pallet, vehicle and layer, the model decides whether the pallet is placed there, its position and its rotation. The solver minimizes:

```text
total stops across all used vehicles + 100 × total load imbalance
```

The search stops when it proves a solution optimal or reaches the time limit. In the second case it returns the best solution found, so results can differ between runs.

## Current limitations

- **Travel time is not calculated yet.** The code contains an OSRM-based routing step, but it is disabled: `duration` is a fixed placeholder, and the visit order (sources first, then destinations) is not optimized.
- The vehicle `cost` column is read but does not affect the result.
- Large inputs can be slow, because the model grows quickly with the number of pallets, vehicles and locations.

## Project structure

```text
├── Data/                         # Sample input files
├── Plot/                         # Generated 3D plots
├── pallet arrangement 3D.py      # Command-line version
├── pallet arrangement 3D app.py  # Desktop app
├── demo.gif
├── requirements.txt
├── result.json                   # Sample result
└── result.xlsx                   # Sample result
```

## License

Released under the [MIT License](LICENSE).
