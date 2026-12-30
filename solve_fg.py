# Formaliser's Gauntlet -- instance FG-4706839ADF
# Solver: OR-Tools CP-SAT (ortools.sat.python.cp_model)
from ortools.sat.python import cp_model

INSTANCE_TOKEN = "FG-4706839ADF"

machines = ["M1","M2","M3","M4","M5","M6"]
tier = {m: i+1 for i, m in enumerate(machines)}  # M1=tier1 (highest priority) ... M6=tier6

jobs = [f"J{i}" for i in range(1,19)]

cost = {
"J1": {"M1":12,"M2":13,"M3":7,"M4":12,"M5":9,"M6":3},
"J2": {"M1":7,"M2":10,"M3":11,"M4":9,"M5":1,"M6":8},
"J3": {"M1":13,"M2":2,"M3":8,"M4":13,"M5":11,"M6":8},
"J4": {"M1":1,"M2":11,"M3":10,"M4":9,"M5":10,"M6":11},
"J5": {"M1":11,"M2":12,"M3":12,"M4":7,"M5":8,"M6":2},
"J6": {"M1":10,"M2":8,"M3":12,"M4":7,"M5":3,"M6":13},
"J7": {"M1":7,"M2":10,"M3":2,"M4":8,"M5":13,"M6":9},
"J8": {"M1":10,"M2":1,"M3":7,"M4":11,"M5":11,"M6":13},
"J9": {"M1":1,"M2":9,"M3":7,"M4":12,"M5":9,"M6":9},
"J10": {"M1":1,"M2":12,"M3":7,"M4":10,"M5":9,"M6":13},
"J11": {"M1":1,"M2":12,"M3":10,"M4":8,"M5":7,"M6":12},
"J12": {"M1":12,"M2":7,"M3":7,"M4":10,"M5":2,"M6":9},
"J13": {"M1":10,"M2":10,"M3":12,"M4":3,"M5":9,"M6":11},
"J14": {"M1":10,"M2":7,"M3":10,"M4":2,"M5":12,"M6":8},
"J15": {"M1":9,"M2":11,"M3":13,"M4":7,"M5":10,"M6":1},
"J16": {"M1":9,"M2":1,"M3":9,"M4":12,"M5":8,"M6":10},
"J17": {"M1":11,"M2":12,"M3":12,"M4":3,"M5":11,"M6":13},
"J18": {"M1":1,"M2":2,"M3":13,"M4":8,"M5":7,"M6":13},
}

# Eligibility RECONCILED per brief Section B + Section F/G (F waived -> J4 keeps M1):
eligibility = {
"J1": ["M3","M4","M5","M6"],
"J2": ["M1","M5","M6"],
"J3": ["M1","M2","M3"],
"J4": ["M1","M2","M4"],   # brief Section B + G waiver (data snapshot wrongly drops M1)
"J5": ["M2","M6"],
"J6": ["M1","M4","M5"],
"J7": ["M1","M3","M4","M5"],
"J8": ["M2","M3"],
"J9": ["M1","M2","M6"],
"J10": ["M1","M4","M5"],
"J11": ["M1","M2","M3","M4"],
"J12": ["M4","M5"],
"J13": ["M3","M4"],
"J14": ["M4","M6"],
"J15": ["M1","M3","M6"],
"J16": ["M2","M5"],
"J17": ["M2","M3","M4"],
"J18": ["M1","M2"],
}

conflicts = [("J12","J18"),("J3","J6"),("J4","J6"),("J16","J6"),("J13","J7")]
precedence = [("J17","J1"),("J7","J14"),("J3","J15"),("J4","J2")]  # first strictly higher priority (lower tier) than second
capacity = 4
exact_line, exact_count = "M2", 4

model = cp_model.CpModel()

# x[j] = index into machines list (0..5), only valid if eligible
x = {}
assign_bool = {}  # assign_bool[j][m] boolean
for j in jobs:
    x[j] = model.NewIntVar(0, 5, f"x_{j}")
    assign_bool[j] = {}
    allowed = []
    for mi, m in enumerate(machines):
        b = model.NewBoolVar(f"a_{j}_{m}")
        assign_bool[j][m] = b
        if m in eligibility[j]:
            allowed.append(b)
        else:
            model.Add(b == 0)
    model.Add(sum(assign_bool[j][m] for m in machines) == 1)
    # link x to assign_bool
    model.Add(x[j] == sum(mi * assign_bool[j][machines[mi]] for mi in range(6)))

# capacity constraints
for m in machines:
    total = sum(assign_bool[j][m] for j in jobs)
    if m == exact_line:
        model.Add(total == exact_count)
    else:
        model.Add(total <= capacity)

# conflicts: not same line
for (a,b) in conflicts:
    for m in machines:
        model.Add(assign_bool[a][m] + assign_bool[b][m] <= 1)

# precedence: tier(a) < tier(b)  (lower index = higher priority)
for (a,b) in precedence:
    model.Add(x[a] < x[b])

# objective
total_cost = sum(assign_bool[j][m] * cost[j][m] for j in jobs for m in machines)
model.Minimize(total_cost)

solver = cp_model.CpSolver()
solver.parameters.max_time_in_seconds = 30
solver.parameters.num_search_workers = 8
status = solver.Solve(model)

print("status:", solver.StatusName(status))
if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    assignment = {}
    for j in jobs:
        for m in machines:
            if solver.Value(assign_bool[j][m]) == 1:
                assignment[j] = m
    print("objective:", solver.ObjectiveValue())
    print("assignment:", assignment)
    # verify
    counts = {m:0 for m in machines}
    for j,m in assignment.items():
        counts[m]+=1
    print("line counts:", counts)
