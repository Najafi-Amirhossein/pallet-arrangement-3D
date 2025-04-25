# pallet-arrangement-3D
# 3D Bin Packing with Source-Destination Optimization

This project implements a 3D bin packing algorithm using Google OR-Tools, designed to efficiently pack pallets into trucks (bins), while considering multiple real-world constraints, including:

- Different source and destination locations for each pallet
- Layered stacking with precedence constraints (e.g., based on delivery sequence)
- A post-processing heuristic to improve unloading sequence
- Objective: Minimize total number of used bins and the number of unique destination combinations within each bin

## Features

✅ Constraint programming with OR-Tools  
✅ Support for multiple layers in each bin  
✅ Custom heuristics to reorder stacked pallets based on route  
✅ Penalty for mixing destinations in the same bin  
✅ Support for multiple pallet types and sizes  

## Project Structure

- `main.py` – Main model building and solver logic
- `heuristics.py` – Custom post-processing heuristic for adjusting stack order
- `visualization.py` – Optional (for bin content visualization)
- `data/` – Example input data (JSON or CSV)
- `output/` – Saved solutions or logs
- `requirements.txt` – Python dependencies

## How to Run

1. **Install dependencies**  
   ```bash
   pip install -r requirements.txt
