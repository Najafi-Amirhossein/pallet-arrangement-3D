# Pallet Arrangement 3D

This repository contains a Python implementation for solving the 3D pallet arrangement and bin packing problem using constraint programming. The solution leverages the OR-Tools library to optimize the placement of boxes (pallets) into bins (vehicles) while considering constraints such as weight limits, stacking rules, and travel costs.

---

## Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [Requirements](#requirements)
4. [Input Files](#input-files)
5. [Code Structure](#code-structure)
6. [Usage](#usage)
7. [Output](#output)
8. [Visualization](#visualization)
9. [Performance](#performance)
10. [License](#license)

---

## Overview

The goal of this project is to optimize the arrangement of pallets in 3D space within bins (vehicles) while minimizing travel costs and ensuring constraints such as weight limits, stacking rules, and spatial constraints are met. The solution also calculates the optimal travel route for the bins based on source and destination locations.

---

## Features

- **3D Bin Packing**: Optimizes the placement of pallets in bins considering dimensions, weight, and stacking constraints.
- **Travel Cost Optimization**: Calculates the optimal travel route for bins using OSRM (Open Source Routing Machine).
- **Visualization**: Provides 3D visualizations of the bin packing solution using Matplotlib and Plotly.
- **Constraint Programming**: Uses OR-Tools to enforce constraints such as no-overlap, weight limits, and stacking rules.
- **Dynamic Input Handling**: Reads input data from CSV files for boxes, bins, and locations.

---

## Requirements

To run this project, you'll need to install the following dependencies:

- Python 3.8 or higher
- `matplotlib` (for 3D plotting)
- `plotly` (for interactive 3D plotting)
- `numpy` (for numerical operations)
- `random` (for random selection of colors)
- `datetime` (for performance tracking)
- `json` (for saving the results)
- `matplotlib.colors` (for color management)

You can install the necessary dependencies using pip:

```bash
pip install matplotlib ortools numpy plotly pandas requests
