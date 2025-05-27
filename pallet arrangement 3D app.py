import matplotlib.pyplot as plt
from ortools.sat.python import cp_model
from ortools.constraint_solver import pywrapcp, routing_enums_pb2
import numpy as np
import matplotlib.colors as mcolors
import random
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import plotly.graph_objects as go
import pandas as pd
import math
import itertools
from itertools import combinations
import plotly.graph_objects as go
from datetime import datetime
import json
import sys
import requests
import os
import glob
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import ttk

# --- Your functions (read_deta, get_cost, get_location_combinations_cost, etc.) remain unchanged ---

# We'll modify read_deta to accept file paths
def read_deta(pallet_path, vehicle_path, location_path):
    df_main = pd.read_excel(pallet_path)
    df = df_main.copy()
    df["N"] = 1
    df.reset_index(inplace = True , drop = True)
    boxes = []
    for _ , row in df.iterrows():
        boxes.append({"uuid": row["uuid"],"source": row["source"], "type":row["type"],
                      "length": int(row["X"]),"width": int(row["Y"]), "height": int(row["Z"]),
                      "weight": int(row["weight"]), "number": int(row["N"]), 
                      "destination": row["destination"]})
    
    vehicle = pd.read_excel(vehicle_path)
    bins = []
    for _ , row in vehicle.iterrows():
        bins.append({"uuid": row["uuid"],"length": int(row["X"]),"width": int(row["Y"]), "height": int(row["Z"]), "weight_limit": int(row["weight_limit"]), "cost": int(row["cost"])})
    
    location_df = pd.read_excel(location_path)
    location = {}
    for _ , row in location_df.iterrows():
        location.update({row["uuid"]: (row["lat"], row["lon"])})
    return boxes , bins, location    

def get_cost(points, All_sources, All_destinations):
    # جداسازی مبداها و مقصدها
    sources = [p for p in points if p in All_sources]
    destinations = [p for p in points if p in All_destinations]

    return {
        "Trip": sources + destinations,
        "duration": 10,
        "cost": len(points)
    }

    best_trip = None
    best_duration = float("inf")

    # تولید تمام ترتیب‌های ممکن از نقاط
    for perm_sources in itertools.permutations(sources):
        for perm_destinations in itertools.permutations(destinations):
            ordered_trip = list(perm_sources) + list(perm_destinations)
        
            # ساخت URL برای OSRM Table
            base_url = "http://2.144.233.208/osrm/table/v1/driving/"
            coords = "".join(f"{location[p][1]},{location[p][0]};" for p in ordered_trip).strip(";")
            url = f"{base_url}{coords}?annotations=duration"

            try:
                response = requests.get(url)
                response.raise_for_status()
            except requests.RequestException as e:
                print(f"Request failed: {e}")
                continue

            durations = response.json().get("durations")
            if durations is None:
                continue

            # جمع مدت‌زمان بین نقاط بازدید به ترتیب
            total_duration = sum(
                durations[i][i+1] for i in range(len(ordered_trip) - 1)
                if durations[i][i+1] is not None
            )

            # اگر بهترینه، ذخیره کن
            if total_duration < best_duration:
                best_duration = total_duration
                best_trip = ordered_trip

    return {
        "Trip": best_trip,
        "duration": best_duration,
        "cost": len(points)
    }
    
    
def get_location_combinations_cost(locations, All_sources, All_destinations):
    source = list(All_sources)
    destination = list(All_destinations)
    location_combinations={}
    for r in range(1, len(source) + 1):
        for rp in range(1, len(destination) + 1):
            for combo in combinations(source, r):
                for combop in combinations(destination, rp):
                        location_combinations.update({tuple(list(combo) + list(combop)): get_cost(list(combo+combop), All_sources, All_destinations)})
    return location_combinations

def euclidean_distance(loc1, loc2):
    return math.sqrt((loc1[0] - loc2[0]) ** 2 + (loc1[1] - loc2[1]) ** 2)

def bin_packing_3D(boxes, bins, location):
    model = cp_model.CpModel()
    
    rectangles = []
    for i in boxes:
        rectangles.append({
            "pallet_id": i["uuid"],
            "source": i["source"],
            "length": i["length"],
            "width": i["width"],
            "height": i["height"],
            "weight": i["weight"],
            "type"  : i["type"],
            "count": i.get("number", 1),
            "destination": i["destination"],
        })
    
    All_sources = set(rec["source"] for rec in rectangles)
    All_destinations = set(rec["destination"] for rec in rectangles)
    location_combinations = get_location_combinations_cost(location, All_sources, All_destinations)
    
    # Create variables for positions, assignment, rotation, and bin usage
    x = {}
    y = {}
    selected_bin = {}
    bin_used = {}
    no_rot = {}
    rot = {}
    max_levels = 2
    
    for i, rec in enumerate(rectangles):
        for j, bin_a in enumerate(bins):
            for l in range(1, max_levels + 1):
                x[i, j, l] = model.NewIntVar(0, bin_a["length"], f"x_{i}_{j}_{l}")
                y[i, j, l] = model.NewIntVar(0, bin_a["width"], f"y_{i}_{j}_{l}")
                
                selected_bin[i, j, l] = model.NewBoolVar(f"selected_bin_{i}_{j}_{l}")
                no_rot[i, j, l] = model.NewBoolVar(f"no_rot_{i}_{j}_{l}")
                rot[i, j, l] = model.NewBoolVar(f"rot_{i}_{j}_{l}")
                
                # Enforce rotation only if selected
                # model.Add(no_rot[i, j, l] + rot[i, j, l] == selected_bin[i, j, l])
                model.Add(no_rot[i, j, l] + rot[i, j, l] == 1).OnlyEnforceIf(selected_bin[i, j, l])
                # Enforce x and y to take values only if the bin is selected
                # model.Add(x[i, j, l] > 0).OnlyEnforceIf(selected_bin[i, j, l])
                # model.Add(y[i, j, l] > 0).OnlyEnforceIf(selected_bin[i, j, l])
                model.Add(x[i, j, l] == 0).OnlyEnforceIf(selected_bin[i, j, l].Not())
                model.Add(y[i, j, l] == 0).OnlyEnforceIf(selected_bin[i, j, l].Not())
    # Bin used flag
    for j, bin_a in enumerate(bins):
        # collect the literals in one list
        lit_list = [
            selected_bin[i, j, l]
            for i in range(len(rectangles))
            for l in range(1, max_levels + 1)
        ]
        bin_used[j] = model.NewBoolVar(f"bin_used_{j}")
        model.Add(cp_model.LinearExpr.sum(lit_list) > 0).OnlyEnforceIf(bin_used[j])
        model.Add(cp_model.LinearExpr.sum(lit_list) == 0).OnlyEnforceIf(bin_used[j].Not())
        
    # Each rectangle to exactly one bin
    for i, rec in enumerate(rectangles):
        model.AddExactlyOne(selected_bin[i, j, l] for j in range(len(bins)) for l in range(1, max_levels + 1))
    
    for j, bin_a in enumerate(bins):
        var_list, wt_list = [], []
        for i, rec in enumerate(rectangles):
            for l in range(1, max_levels + 1):
                var_list.append(selected_bin[i, j, l])
                wt_list.append(rec["weight"])
        model.Add(
            cp_model.LinearExpr.weighted_sum(var_list, wt_list)
            <= bin_a["weight_limit"]
        )


    # No-overlap with rotation
    for j, bin_a in enumerate(bins):
        for l in range(1, max_levels + 1):  # max_levels
            x_intervals = []
            y_intervals = []
            for i, box in enumerate(rectangles):
                # Non-rotated placement
                xi_nr = model.NewOptionalIntervalVar(
                    x[i, j, l], box["length"], x[i, j, l] + box["length"], no_rot[i, j, l], f"x_nr_{i}_{j}_{l}")
                yi_nr = model.NewOptionalIntervalVar(
                    y[i, j, l], box["width"], y[i, j, l] + box["width"], no_rot[i, j, l], f"y_nr_{i}_{j}_{l}")
                # Rotated placement
                xi_r = model.NewOptionalIntervalVar(
                    x[i, j, l], box["width"], x[i, j, l] + box["width"], rot[i, j, l], f"x_r_{i}_{j}_{l}")
                yi_r = model.NewOptionalIntervalVar(
                    y[i, j, l], box["length"], y[i, j, l] + box["length"], rot[i, j, l], f"y_r_{i}_{j}_{l}")
                # Containment
                model.Add(x[i, j, l] + box["length"] <= bin_a["length"]).OnlyEnforceIf(no_rot[i, j, l])
                model.Add(y[i, j, l] + box["width"] <= bin_a["width"]).OnlyEnforceIf(no_rot[i, j, l])
                model.Add(x[i, j, l] + box["width"] <= bin_a["length"]).OnlyEnforceIf(rot[i, j, l])
                model.Add(y[i, j, l] + box["length"] <= bin_a["width"]).OnlyEnforceIf(rot[i, j, l])
                
                x_intervals.extend([xi_nr, xi_r])
                y_intervals.extend([yi_nr, yi_r])
            model.AddNoOverlap2D(x_intervals, y_intervals)
    
    # Stacking constraints: i@level l ⇒ ∃ k at same (x,y) on level l–1
    # === Stacking constraints: only allow i@j,l if ∃ k@j,l-1 with same x,y, dims & rotation ===
    for i, rec1 in enumerate(rectangles):
        for j, bin_a in enumerate(bins):
            for l in range(2, max_levels + 1):
                support_literals = []
                for k, rec2 in enumerate(rectangles):
                    # --- sel_below: k is actually used in bin j @ level l-1
                    sel_below = selected_bin[k, j, l-1]

                    # --- same x / y
                    x_eq = model.NewBoolVar(f"x_eq_{i}_{k}_{j}_{l}")
                    model.Add(x[i, j, l] == x[k, j, l-1]).OnlyEnforceIf(x_eq)
                    model.Add(x[i, j, l] != x[k, j, l-1]).OnlyEnforceIf(x_eq.Not())

                    y_eq = model.NewBoolVar(f"y_eq_{i}_{k}_{j}_{l}")
                    model.Add(y[i, j, l] == y[k, j, l-1]).OnlyEnforceIf(y_eq)
                    model.Add(y[i, j, l] != y[k, j, l-1]).OnlyEnforceIf(y_eq.Not())

                    # --- same rotation state
                    rot_eq = model.NewBoolVar(f"rot_eq_{i}_{k}_{j}_{l}")
                    # rot flags are booleans, so equality is a single Add()
                    model.Add(rot[i, j, l] == rot[k, j, l-1]).OnlyEnforceIf(rot_eq)
                    model.Add(rot[i, j, l] != rot[k, j, l-1]).OnlyEnforceIf(rot_eq.Not())

                    # --- same effective length & width
                    # define effective-length for i and k as linear expressions
                    len_i = rec1["length"] * no_rot[i, j, l] + rec1["width"] * rot[i, j, l]
                    len_k = rec2["length"] * no_rot[k, j, l-1] + rec2["width"] * rot[k, j, l-1]
                    wid_i = rec1["width"]  * no_rot[i, j, l] + rec1["length"] * rot[i, j, l]
                    wid_k = rec2["width"]  * no_rot[k, j, l-1] + rec2["length"] * rot[k, j, l-1]

                    len_eq = model.NewBoolVar(f"len_eq_{i}_{k}_{j}_{l}")
                    model.Add(len_i == len_k).OnlyEnforceIf(len_eq)
                    model.Add(len_i != len_k).OnlyEnforceIf(len_eq.Not())

                    wid_eq = model.NewBoolVar(f"wid_eq_{i}_{k}_{j}_{l}")
                    model.Add(wid_i == wid_k).OnlyEnforceIf(wid_eq)
                    model.Add(wid_i != wid_k).OnlyEnforceIf(wid_eq.Not())

                    # --- same type
                    type_eq = model.NewBoolVar(f"type_eq_{i}_{k}_{j}_{l}")
                    model.Add(rec1["type"] == rec2["type"]).OnlyEnforceIf(type_eq)
                    model.Add(rec1["type"] != rec2["type"]).OnlyEnforceIf(type_eq.Not())

                    # --- support_k ⇔ sel_below ∧ x_eq ∧ y_eq ∧ rot_eq ∧ len_eq ∧ wid_eq ∧ type_eq
                    support = model.NewBoolVar(f"support_{i}_{k}_{j}_{l}")
                    model.AddBoolAnd([sel_below, x_eq, y_eq, rot_eq, len_eq, wid_eq, type_eq])\
                        .OnlyEnforceIf(support)
                    model.AddBoolOr([sel_below.Not(),
                                    x_eq.Not(),
                                    y_eq.Not(),
                                    rot_eq.Not(),
                                    len_eq.Not(),
                                    wid_eq.Not(),
                                    type_eq.Not()])\
                        .OnlyEnforceIf(support.Not())

                    support_literals.append(support)

                # if i is placed at (j,l), at least one valid support must exist
                model.AddBoolOr([selected_bin[i, j, l].Not()] + support_literals)

    pallet_heights = {rec["type"]: rec["height"] for rec in rectangles}

    # --- ۱. محاسبهٔ حداکثر تعداد لایه مجاز برای هر bin و هر pallet type ---
    blocked_types = [rec["type"] for rec in rectangles if "FP" in rec["type"]]

    max_stack = {}
    for j, bin_a in enumerate(bins):
        H_bin = bin_a["height"]
        for t, h in pallet_heights.items():
            # H_bin//h = تعداد پالت از نوع t که می‌شود روی هم چید
            if t in blocked_types:
                max_stack[(j, t)] = 1
            else:
                max_stack[(j, t)] = H_bin // h

    for j, bin_a in enumerate(bins):
        for k, rec_k in enumerate(rectangles):
            t = rec_k["type"]
            max_allowed = max_stack[(j, t)]
            for l in range(2, max_levels + 1):
                if l > max_allowed:
                    # اگر لایه بزرگ‌تر از مجاز باشد: پالت k در این لایه نباید قرار بگیرد
                    model.Add(selected_bin[k, j, l] == 0)
                else:
                    pass
    
    # --- ۱. تعریف متغیرهای کمکی برای هر bin ---
    # --- ۱. تعریف متغیرهای کمکی برای هر bin ---
    total_weight = {}        # مجموع وزن در هر bin
    weighted_sum_x = {}      # مجموع وزن ضربدر (2*x + طول مؤثر)
    weighted_sum_y = {}      # مجموع وزن ضربدر (2*y + عرض مؤثر)
    center_diff_x = {}       # تفاوت مرکز ثقل (محور X) ضربدر 2، غیرمنفی
    center_diff_y = {}       # تفاوت مرکز ثقل (محور Y) ضربدر 2، غیرمنفی
    imbalance = {}           # مقدار عدم تمرکز نهایی (جمع قدر مطلق)، غیرمنفی

    max_total_weight = sum(rec["weight"] for rec in rectangles)
    max_x2 = max(bin_a["length"] for bin_a in bins) * max_total_weight
    max_y2 = max(bin_a["width"] for bin_a in bins)  * max_total_weight

    for j, bin_a in enumerate(bins):
        var_list, wt_list = [], []
        for i, rec in enumerate(rectangles):
            for l in range(1, max_levels + 1):
                var_list.append(selected_bin[i, j, l])
                wt_list.append(rec["weight"])
        total_weight[j] = model.NewIntVar(0, max_total_weight, f"total_weight_{j}")
        model.Add(
            total_weight[j] == cp_model.LinearExpr.weighted_sum(var_list, wt_list)
        )


        # ۲. مجموع وزن ضربدر مختصات دو برابر
        #    (2*x + effective_length) و (2*y + effective_width)
        weighted_sum_x[j] = model.NewIntVar( 0, 2 * bin_a["length"] * max_total_weight, f"weighted_sum_x_{j}")
        weighted_sum_y[j] = model.NewIntVar( 0, 2 * bin_a["width"]  * max_total_weight, f"weighted_sum_y_{j}")
        
        var_list_x, wt_list_x = [], []
        for i, rec in enumerate(rectangles):
            for l in range(1, max_levels + 1):
                expr_x = (
                    2 * x[i, j, l]
                    + rec["length"] * no_rot[i, j, l]
                    + rec["width"]  * rot[i, j, l]
                )
                var_list_x.append(expr_x)
                wt_list_x.append(rec["weight"])

        model.Add(
            weighted_sum_x[j] == cp_model.LinearExpr.weighted_sum(var_list_x, wt_list_x)
        )

        #TODO     
        var_list_y = []; wt_list_y  = []
        for i, rec in enumerate(rectangles):
            for l in range(1, max_levels + 1):
                # expression for this rectangle@level on the Y-axis
                expr_y = (
                    2 * y[i, j, l]
                    + rec["width"]  * no_rot[i, j, l]
                    + rec["length"] * rot[i, j, l]
                )
                var_list_y.append(expr_y)
                wt_list_y.append(rec["weight"])

        # Constrain it via the optimized weighted_sum builder
        model.Add(
            weighted_sum_y[j] == cp_model.LinearExpr.weighted_sum(var_list_y, wt_list_y)
        )

        # ۳. تفاوت مرکز ثقل با مرکز هندسی bin (ضربدر 2)
        #    مرکز هندسی ضربدر 2: bin_a["length"] یا bin_a["width"]
        center_diff_x[j] = model.NewIntVar(
            0, max_x2, f"center_diff_x_{j}"
        )
        center_diff_y[j] = model.NewIntVar(
            0, max_y2, f"center_diff_y_{j}"
        )

        # ۴. اعمال AddAbsEquality مستقیماً
        #    ΔX2 = |weighted_sum_x - length_bin * total_weight|
        model.AddAbsEquality(
            center_diff_x[j],
            weighted_sum_x[j] - bin_a["length"] * total_weight[j]
        )
        #    ΔY2 = |weighted_sum_y - width_bin * total_weight|
        model.AddAbsEquality(
            center_diff_y[j],
            weighted_sum_y[j] - bin_a["width"]  * total_weight[j]
        )

        # ۵. منعطف‌سازی نهایی (غیرمنفی)
        imbalance[j] = model.NewIntVar(
            0, max_x2 + max_y2, f"imbalance_{j}"
        )
        model.Add(imbalance[j] == center_diff_x[j] + center_diff_y[j])


    # Objective: travel cost
    total_cost = model.NewIntVar(0, 1000000, "total_cost")

    total_selected = {}
    for j in range(len(bins)):
        lit_list = [
            selected_bin[i, j, l]
            for i in range(len(rectangles))
            for l in range(1, max_levels + 1)
        ]
        total_selected[j] = model.NewIntVar(0, len(rectangles)*max_levels, f"total_selected_{j}")
        model.Add(
            total_selected[j] == cp_model.LinearExpr.sum(lit_list)
        )


    # ۲. تعریف متغیرهای کانالینگ برای هر ترکیب مبدا/مقصد
    location_combination_in_bin = {}
    for j, bin_a in enumerate(bins):
        for combo in location_combinations:
            var = model.NewBoolVar(f"combo_{combo}_in_bin_{j}")  # یک BoolVar جدید برای هر combo :contentReference[oaicite:0]{index=0}
            location_combination_in_bin[(combo, j)] = var

            # a) مجموع پالت‌های مطابق با combo
            good_vars = [
                selected_bin[i, j, l]
                for i, rec in enumerate(rectangles)
                for l in range(1, max_levels + 1)
                if rec["source"] in combo and rec["destination"] in combo
            ]
            model.Add(
                cp_model.LinearExpr.sum(good_vars) == total_selected[j]
            ).OnlyEnforceIf(var)
            model.Add(total_selected[j] > 0).OnlyEnforceIf(var)                      # لازم است bin خالی نباشد :contentReference[oaicite:2]{index=2}

    # ۳. الزام به انتخاب دقیقاً یک combo برای هر binِ استفاده‌شده
    for j in range(len(bins)):
        model.Add(
            sum(location_combination_in_bin[(combo, j)]
                for combo in location_combinations)
            == bin_used[j]
        )  # استفاده از XOr-like sum == 1 برای کانالینگ :contentReference[oaicite:4]{index=4}
                
    # Calculate the total travel cost based on location combinations
    obj_vars, obj_wts = [], []
    for j in range(len(bins)):
        for combo, combo_cost in location_combinations.items():
            obj_vars.append(location_combination_in_bin[(combo, j)])
            obj_wts.append(combo_cost["cost"])
        obj_vars.append(imbalance[j])
        obj_wts.append(100)

    model.Add(total_cost == cp_model.LinearExpr.weighted_sum(obj_vars, obj_wts))
    model.Minimize(total_cost)

    terminate = False

    class ObjectiveValueCallback(cp_model.CpSolverSolutionCallback):
        def __init__(self, target_value):
            cp_model.CpSolverSolutionCallback.__init__(self)
            nonlocal terminate
            self._target_value = target_value
            self._stop = False

        def on_solution_callback(self):
            current_obj = self.ObjectiveValue()
            print(f"New solution found with objective value: {current_obj}")
            if current_obj <= self._target_value:
                print(f"Objective value {current_obj} reached the target of {self._target_value}. Stopping solver.")
                terminate = True
                self.StopSearch()
                self._stop = True
                
    print("Start solving model ...")
    solver = cp_model.CpSolver()
    # solver.parameters.log_search_progress = True
    solver.parameters.fill_tightened_domains_in_response = True
    # solver.parameters.presolve_probing_deterministic_time_limit = 10
    solver.parameters.use_energetic_reasoning_in_no_overlap_2d = True
    solver.parameters.use_timetabling_in_no_overlap_2d = True
    solver.parameters.use_timetabling_in_no_overlap_2d = True
    # solver.parameters.num_workers = 4 # use 8 cores
    solver.parameters.max_time_in_seconds = 30 # 60s time limit
    target_objective_value = 2
    callback = ObjectiveValueCallback(target_objective_value)

    # Solve the model with the callback
    status = solver.SolveWithSolutionCallback(model, callback)
    # status = solver.Solve(model)

    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE or terminate == True:
        print("Solution found.")
        solution = {j["uuid"]: {l: [] for l in range(1, max_levels + 1)} for j in bins}  # ساختار مشابه مثال‌های OR-Tools&#8203;:contentReference[oaicite:1]{index=1}

        for j, bin_a in enumerate(bins):
            trip_cost = 0
            flag = False
            for combo, cost in location_combinations.items():
                if solver.Value(location_combination_in_bin[(combo, j)]) > 0 and cost["cost"] > trip_cost:
                    flag = True
                    trip_cost = cost["cost"]
                    trip_combo = combo
                    trip_info = cost
            
            # Convert trip_info["Trip"] to desired format
            if flag == True:
                trip_info["Trip_modified"] = [
                {"type": "source" if uuid in All_sources else "destination", "uuid": uuid}
                for uuid in trip_info["Trip"]
                ]
                print(f"Bin {j}: {trip_combo} => Cost: {trip_info['cost']}")
                print("Trip:", trip_info["Trip_modified"])
                print("Duration:", trip_info["duration"])
                print("Imbalance:", solver.Value(imbalance[j]))
                print(f"Bin {j}: diff X = {solver.Value(center_diff_x[j])}, "
                    f"diff Y = {solver.Value(center_diff_y[j])}, "
                    f"Imbalance = {solver.Value(imbalance[j])}")
                print("==================")
                
            bin_uuid = bin_a["uuid"]
            if flag:
                # ذخیره اطلاعات مسیر ماشین
                solution[bin_uuid]["trip_info"] = trip_info["Trip_modified"]      # مسیر به‌صورت لیست منبع‌ها&#8203;:contentReference[oaicite:2]{index=2}
                solution[bin_uuid]["duration"] = trip_info["duration"]   # مدت‌زمان کل سفر

            # اضافه کردن پالت‌های لایه‌های 1…max_levels
            for i, rec in enumerate(rectangles):
                for l in range(1, max_levels + 1):
                    if solver.Value(selected_bin[i, j, l]) == 1:
                        x_val = solver.Value(x[i, j, l])
                        y_val = solver.Value(y[i, j, l])
                        rotated_flag = solver.Value(rot[i, j, l])
                        eff_l = rec["width"] if rotated_flag else rec["length"]
                        eff_w = rec["length"] if rotated_flag else rec["width"]
                        solution[bin_uuid][l].append({
                            "pallet_id":rec["pallet_id"],
                            "x_val": x_val,
                            "y_val": y_val,
                            "length": eff_l,
                            "width": eff_w,
                            "height": rec["height"],
                            "weight": rec["weight"],
                            "count": rec["count"],
                            "type": rec["type"],
                            "source": rec["source"],
                            "destination": rec["destination"],
                            "rotated": bool(rotated_flag)
                        })

        print("Total Cost:", solver.Value(total_cost))

        # در نهایت
        return solution
        
    elif status == cp_model.INFEASIBLE:
        print("No solution found.")
        sys.exit()
    else:
        print("Unknown solve Or no feasible solutions have been found during the timelimit.")
        sys.exit()

def plot_solution_3d(bins, solution, boxes):
    colors = ["blue", "red", "green", "purple", "orange", "gold", "brown", "cyan", "olive", "teal", "darkkhaki", "springgreen", "navy", "pink"]

    # Ensure enough colors for the rectangles
    while len(colors) <= len(boxes):
        new_color = random.choice(list(mcolors.CSS4_COLORS.keys()))
        if new_color not in colors:
            colors.append(new_color)

    for bin_uuid, data in solution.items():
        if not data or "trip_info" not in data:
            continue

        bin_length = next(bin_a["length"] for bin_a in bins if bin_a["uuid"] == bin_uuid)
        bin_width = next(bin_a["width"] for bin_a in bins if bin_a["uuid"] == bin_uuid)
        bin_height = next(bin_a["height"] for bin_a in bins if bin_a["uuid"] == bin_uuid)

        fig = plt.figure(figsize=(10, 10))
        ax = fig.add_subplot(111, projection='3d')
        ax.set_xlim(0, bin_length)
        ax.set_ylim(0, bin_width)
        ax.set_zlim(0, bin_height)
        ax.set_title(f"Bin {bin_uuid} (L: {bin_length}, W: {bin_width}, H: {bin_height})")
        ax.set_xlabel("Length")
        ax.set_ylabel("Width")
        ax.set_zlabel("Height")

        # Draw bin boundary
        r = [0, bin_length]
        X, Y = np.meshgrid(r, r)
        ax.plot_surface(X, Y, np.zeros_like(X), alpha=0.1, color='gray')
        ax.plot_surface(X, Y, np.full_like(X, bin_height), alpha=0.1, color='gray')
        ax.plot_surface(X, np.zeros_like(X), Y, alpha=0.1, color='gray')
        ax.plot_surface(X, np.full_like(X, bin_width), Y, alpha=0.1, color='gray')
        ax.plot_surface(np.zeros_like(X), X, Y, alpha=0.1, color='gray')
        ax.plot_surface(np.full_like(X, bin_length), X, Y, alpha=0.1, color='gray')

        # Draw rectangles as 3D boxes
        color_index = 0
        for level, rows in data.items():
            if not isinstance(level, int):  # Skip non-level keys like "trip_info" or "duration"
                continue
            for i, row in enumerate(rows):
                x_val = row.get("x_val")
                y_val = row.get("y_val")
                length = row.get("length")
                width = row.get("width")
                height = row.get("height")

                if x_val is None or y_val is None or length is None or width is None or height is None:
                    print(f"Error: Missing required values in solution for bin {bin_uuid}. Skipping this rectangle.")
                    continue

                z_val = (level - 1) * height  # Adjust z_val based on the level

                # Define vertices for a box
                vertices = [
                    [x_val, y_val, z_val],
                    [x_val + length, y_val, z_val],
                    [x_val + length, y_val + width, z_val],
                    [x_val, y_val + width, z_val],
                    [x_val, y_val, z_val + height],
                    [x_val + length, y_val, z_val + height],
                    [x_val + length, y_val + width, z_val + height],
                    [x_val, y_val + width, z_val + height],
                ]

                # Define the faces of the box
                faces = [
                    [vertices[0], vertices[1], vertices[5], vertices[4]],  # Front face
                    [vertices[1], vertices[2], vertices[6], vertices[5]],  # Right face
                    [vertices[2], vertices[3], vertices[7], vertices[6]],  # Back face
                    [vertices[3], vertices[0], vertices[4], vertices[7]],  # Left face
                    [vertices[0], vertices[1], vertices[2], vertices[3]],  # Bottom face
                    [vertices[4], vertices[5], vertices[6], vertices[7]],  # Top face
                ]

                # Add the box to the plot
                poly3d = Poly3DCollection(faces, facecolors=colors[color_index % len(colors)], linewidths=1, edgecolors='black', alpha=0.8)
                ax.add_collection3d(poly3d)

                # Add text label at the center of the box
                ax.text(
                    x_val + length / 2,
                    y_val + width / 2,
                    z_val + height / 2,
                    f"{row['source']}->{row['destination']}",
                    ha='center',
                    va='center',
                    fontsize=8,
                    color="black",
                    weight="bold"
                )

                color_index += 1

        plt.show()

def plot_solution_3d_plotly(bins, solution, boxes):
    colors = ["blue", "red", "green", "purple", "orange", "gold", "brown", "cyan", "olive", "teal", "darkkhaki", "springgreen", "navy", "pink"]
    while len(colors) <= len(boxes):
        new_color = random.choice(list(mcolors.CSS4_COLORS.keys()))
        if new_color not in colors:
            colors.append(new_color)
    # Delete all files in the "Plot" folder
    plot_folder = "Plot"
    files = glob.glob(f"{plot_folder}/*")
    for file in files:
        try:
            os.remove(file)
        except Exception as e:
            print(f"Error deleting file {file}: {e}")

    for bin_uuid, data in solution.items():
        if not data or "trip_info" not in data:
            continue

        bin_length = next(bin_a["length"] for bin_a in bins if bin_a["uuid"] == bin_uuid)
        bin_width = next(bin_a["width"] for bin_a in bins if bin_a["uuid"] == bin_uuid)
        bin_height = next(bin_a["height"] for bin_a in bins if bin_a["uuid"] == bin_uuid)

        fig = go.Figure()
        index_color = 0

        for level, rows in data.items():
            if not isinstance(level, int):  # Skip non-level keys like "trip_info" or "duration"
                continue
            for i, row in enumerate(rows):
                x_val = row["x_val"]
                y_val = row["y_val"]
                length = row["length"]
                width = row["width"]
                height = row["height"]
                weight = row["weight"]
                count = row["count"]
                source = row["source"]
                destination = row["destination"]
                box_type = row.get("type", "N/A")
                rotated = row.get("rotated", 0)

                z_val = (level - 1) * height

                vertices_x = [x_val, x_val + length, x_val + length, x_val, x_val, x_val + length, x_val + length, x_val]
                vertices_y = [y_val, y_val, y_val + width, y_val + width, y_val, y_val, y_val + width, y_val + width]
                vertices_z = [z_val, z_val, z_val, z_val, z_val + height, z_val + height, z_val + height, z_val + height]

                # Hovertext instead of permanent text
                hover_text = f"Length: {length}<br>Width: {width}<br>Height: {height}<br>Weight: {weight}<br>Count: {count}<br>Source: {source}<br>Destination: {destination}<br>Type: {box_type}<br>Rotated: {rotated}"

                fig.add_trace(go.Mesh3d(
                    x=vertices_x,
                    y=vertices_y,
                    z=vertices_z,
                    color=colors[index_color],
                    opacity=1.0,
                    alphahull=0,
                    hovertext=hover_text,
                    hoverinfo='text',
                    name=f'Box {i}'
                ))
                index_color += 1

        fig.update_layout(
            title=f"Bin {bin_uuid} (Length: {bin_length}, Width: {bin_width}, Height: {bin_height})",
            scene=dict(
                xaxis=dict(title='Length', range=[0, bin_length]),
                yaxis=dict(title='Width', range=[0, bin_width]),
                zaxis=dict(title='Height', range=[0, bin_height]),
                aspectratio=dict(x=bin_length / max(bin_length, bin_width, bin_height),
                                 y=bin_width / max(bin_length, bin_width, bin_height),
                                 z=bin_height / max(bin_length, bin_width, bin_height))
            ),
            margin=dict(l=0, r=0, b=0, t=40)
        )
        fig.write_html(f"Plot/plotly_figure_bin_{bin_uuid}.html")
        fig.show()

def storing_result(solution):
    # ذخیره solution به صورت جیسون
    with open("result.json", "w", encoding="utf-8") as f:
        json.dump(solution, f, indent=4, ensure_ascii=False)
    
    with open("result.json", "r", encoding="utf-8") as f:
        data = json.load(f)
        
    rows = []
    for machine_code, machine_data in data.items():
        trip_info = machine_data.get("trip_info", [])
        source_order = {item["uuid"]: idx+1 for idx, item in enumerate(trip_info) if item["type"] == "source"}
        dest_order = {item["uuid"]: idx+1 for idx, item in enumerate(trip_info) if item["type"] == "destination"}

        pallets = []
        for key, value in machine_data.items():
            if key.isdigit():
                pallets.extend(value)

        group = {}
        for pallet in pallets:
            src = pallet.get("source", "")
            dst = pallet.get("destination", "")
            if (src, dst) not in group:
                group[(src, dst)] = []
            group[(src, dst)].append(pallet.get("pallet_id", ""))

        # ساخت ردیف‌های اکسل
        for (src, dst), pallet_ids in group.items():
            rows.append({
                "کد ماشین": machine_code,
                "کد مبدا": src,
                "کد مقصد": dst,
                "لیست کد پالت‌ها": ", ".join(pallet_ids),
                "ترتیب بازدید مبدا": source_order.get(src, ""),
                "ترتیب بازدید مقصد": dest_order.get(dst, "")
            })

    df = pd.DataFrame(rows)
    df = df.sort_values(['کد ماشین', 'ترتیب بازدید مبدا', 'ترتیب بازدید مقصد'])
    df.to_excel('result.xlsx', index=False)
    
# --- GUI code ---
class BinPackingApp:
    def __init__(self, master):
        self.master = master
        master.title("3D Pallet Arrangement App")
        master.geometry("600x350")
        master.configure(bg="#f0f4f7")

        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TButton", font=("Segoe UI", 12), padding=6)
        style.configure("TLabel", font=("Segoe UI", 12), background="#f0f4f7")
        style.configure("Header.TLabel", font=("Segoe UI", 16, "bold"), background="#f0f4f7", foreground="#2a4d69")

        header = ttk.Label(master, text="3D Pallet Arrangement Optimizer", style="Header.TLabel")
        header.grid(row=0, column=0, columnspan=3, pady=(20, 10), sticky="n")

        self.pallet_path = None
        self.vehicle_path = None
        self.location_path = None

        ttk.Label(master, text="Upload Pallet File (Excel/CSV):").grid(row=1, column=0, sticky="e", padx=10, pady=10)
        self.pallet_btn = ttk.Button(master, text="Browse", command=self.load_pallet)
        self.pallet_btn.grid(row=1, column=1, sticky="w")
        self.pallet_file_lbl = ttk.Label(master, text="", width=30)
        self.pallet_file_lbl.grid(row=1, column=2, sticky="w")

        ttk.Label(master, text="Upload Vehicle File (Excel/CSV):").grid(row=2, column=0, sticky="e", padx=10, pady=10)
        self.vehicle_btn = ttk.Button(master, text="Browse", command=self.load_vehicle)
        self.vehicle_btn.grid(row=2, column=1, sticky="w")
        self.vehicle_file_lbl = ttk.Label(master, text="", width=30)
        self.vehicle_file_lbl.grid(row=2, column=2, sticky="w")

        ttk.Label(master, text="Upload Location File (Excel/CSV):").grid(row=3, column=0, sticky="e", padx=10, pady=10)
        self.location_btn = ttk.Button(master, text="Browse", command=self.load_location)
        self.location_btn.grid(row=3, column=1, sticky="w")
        self.location_file_lbl = ttk.Label(master, text="", width=30)
        self.location_file_lbl.grid(row=3, column=2, sticky="w")

        self.run_btn = ttk.Button(master, text="Run Optimization", command=self.run_optimization, state="disabled")
        self.run_btn.grid(row=4, column=0, columnspan=3, pady=25)

        self.progress = ttk.Progressbar(master, orient="horizontal", length=400, mode="determinate")
        self.progress.grid(row=5, column=0, columnspan=3, pady=(0, 10))

        self.status = ttk.Label(master, text="", foreground="#2a4d69")
        self.status.grid(row=6, column=0, columnspan=3, pady=(0, 10))

    def load_pallet(self):
        path = filedialog.askopenfilename(filetypes=[("Excel or CSV files", "*.xlsx;*.xls;*.csv")])
        if path:
            self.pallet_path = path
            self.pallet_btn.config(text="Change")
            self.pallet_file_lbl.config(text=os.path.basename(path))
        self.check_ready()

    def load_vehicle(self):
        path = filedialog.askopenfilename(filetypes=[("Excel or CSV files", "*.xlsx;*.xls;*.csv")])
        if path:
            self.vehicle_path = path
            self.vehicle_btn.config(text="Change")
            self.vehicle_file_lbl.config(text=os.path.basename(path))
        self.check_ready()

    def load_location(self):
        path = filedialog.askopenfilename(filetypes=[("Excel or CSV files", "*.xlsx;*.xls;*.csv")])
        if path:
            self.location_path = path
            self.location_btn.config(text="Change")
            self.location_file_lbl.config(text=os.path.basename(path))
        self.check_ready()

    def check_ready(self):
        if self.pallet_path and self.vehicle_path and self.location_path:
            self.run_btn.config(state="normal")

    def read_file(self, path):
        ext = os.path.splitext(path)[1].lower()
        if ext in [".xlsx", ".xls"]:
            return pd.read_excel(path)
        elif ext == ".csv":
            return pd.read_csv(path)
        else:
            raise ValueError("Unsupported file type: " + ext)
    def run_optimization(self):
        try:
            self.status.config(text="Reading data...")
            self.progress["value"] = 10
            self.master.update()
            # Use self.read_file to support both Excel and CSV
            df_main = self.read_file(self.pallet_path)
            df = df_main.copy()
            df["N"] = 1
            df.reset_index(inplace=True, drop=True)
            boxes = []
            for _, row in df.iterrows():
                boxes.append({"uuid": row["uuid"], "source": row["source"], "type": row["type"],
                              "length": int(row["X"]), "width": int(row["Y"]), "height": int(row["Z"]),
                              "weight": int(row["weight"]), "number": int(row["N"]),
                              "destination": row["destination"]})

            vehicle = self.read_file(self.vehicle_path)
            bins = []
            for _, row in vehicle.iterrows():
                bins.append({"uuid": row["uuid"], "length": int(row["X"]), "width": int(row["Y"]),
                             "height": int(row["Z"]), "weight_limit": int(row["weight_limit"]), "cost": int(row["cost"])})

            location_df = self.read_file(self.location_path)
            location = {}
            for _, row in location_df.iterrows():
                location.update({row["uuid"]: (row["lat"], row["lon"])})

            self.progress["value"] = 30
            self.status.config(text="Running optimization (this may take a while)...")
            self.master.update()
            solution = bin_packing_3D(boxes, bins, location)
            self.progress["value"] = 80
            self.status.config(text="Plotting and saving results...")
            self.master.update()
            plot_solution_3d_plotly(bins, solution, boxes)
            storing_result(solution)

            self.progress["value"] = 100
            self.status.config(text="Done! Results saved and plotted.")
            messagebox.showinfo("Success", "Optimization complete!\nResults saved to result.json and plots shown.")
            self.progress["value"] = 0
        except Exception as e:
            self.status.config(text="Error occurred.")
            self.progress["value"] = 0
            messagebox.showerror("Error", str(e))

# --- Main block ---
if __name__ == "__main__":
    root = tk.Tk()
    app = BinPackingApp(root)
    root.mainloop()
