"""Build worked_example_solver.xlsx: a 17-point subnetwork as an Excel Solver LP, plus Dijkstra by hand."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import model, networkx as nx
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.workbook.defined_name import DefinedName
G = model.build_graph('base')
S = ['PAB0-ENT','PAB0-CS1','PAB0-EL','PAB1-CS1','PAB1-EL','PAB1-BR','MB3-BR','MB3-MSW','MB3-WW','MB3-ELW','OUT-PAB','OUT-MB','MB1-ENT','MB1-SCC','MB1-MSW','MB1-ELW','MB2-MSW']
H = G.subgraph(S).copy(); s, t = 'PAB0-ENT', 'MB3-WW'
best, path = nx.single_source_dijkstra(H, s, t, weight='cost'); on = set(zip(path, path[1:]))
E = sorted(H.edges(data=True), key=lambda e: (S.index(e[0]), S.index(e[1])))
F = Font(name='Arial', size=10); B = Font(name='Arial', size=10, bold=True); BL = Font(name='Arial', size=10, color='0000FF'); T = Font(name='Arial', size=14, bold=True)
hdr = PatternFill('solid', fgColor='F3F3F3'); yel = PatternFill('solid', fgColor='FFFF00')
desc = {n: G.nodes[n]['description'] for n in S}
wb = Workbook(); ws = wb.active; ws.title = 'README'
n = len(E); last = n + 1
lines = [('Worked example: shortest route as a linear program', T), ('', F),
 ('Trip: PAB main entrance (PAB0-ENT) to Main Building 3rd floor, west wing corridor (MB3-WW).', F),
 (f'A {len(S)}-point, {n}-arc part of the campus network. Times are the base-case arc costs from model.py (seconds).', F), ('', F),
 ('How to solve it in Excel', B),
 ('1. Data > Solver (enable the Solver add-in once under File > Options > Add-ins if it is missing).', F),
 (f'2. The model is already set up: Set Objective = Network!$H$2, To = Min, By Changing = Network!$E$2:$E${last},', F),
 (f'   Constraints: Balance!$D$2:$D${len(S)+1} = Balance!$E$2:$E${len(S)+1}, Make Unconstrained Variables Non-Negative ticked, Method = Simplex LP.', F),
 ('   If Solver opens empty, enter those four settings by hand.', F),
 ('3. Click Solve. The yellow x column fills with 0s and 1s; total time appears in Network!H2.', F),
 ('4. Compare with the "Model answer" column and with the Dijkstra sheet: both give the same route and time.', F), ('', F),
 ('Why the answer is 0/1 without integer constraints', B),
 ('Each column of the flow-balance matrix has one +1 and one -1, so the matrix is totally unimodular and every simplex corner point is integer.', F), ('', F),
 ('Blue numbers are inputs (measured or derived times); edit them and re-run Solver to test sensitivity.', F)]
for i, (v, f) in enumerate(lines, 1): ws.cell(i, 1, v).font = f
ws.column_dimensions['A'].width = 120
ws = wb.create_sheet('Network')
for j, h in enumerate(['From', 'To', 'Type', 'Time c_ij (s)', 'x_ij (Solver)', 'Model answer', '', 'Total time (s)'], 1):
    if h: c = ws.cell(1, j, h); c.font = B; c.fill = hdr
for i, (u, v, d) in enumerate(E, 2):
    ws.cell(i, 1, u).font = F; ws.cell(i, 2, v).font = F; ws.cell(i, 3, d['type']).font = F
    c = ws.cell(i, 4, round(d['cost'], 1)); c.font = BL; c.number_format = '0.0'
    c = ws.cell(i, 5, 0); c.fill = yel; c.font = F
    ws.cell(i, 6, 1 if (u, v) in on else 0).font = F
c = ws.cell(2, 8, f'=SUMPRODUCT(D2:D{last},E2:E{last})'); c.font = B; c.number_format = '0.0'
ws.cell(4, 8, 'Model answer total (s)').font = B
c = ws.cell(5, 8, f'=SUMPRODUCT(D2:D{last},F2:F{last})'); c.font = F; c.number_format = '0.0'
for col, w in zip('ABCDEFGH', [12, 12, 10, 13, 13, 13, 3, 30]): ws.column_dimensions[col].width = w
ws.freeze_panes = 'A2'
wb2 = wb.create_sheet('Balance')
for j, h in enumerate(['Point', 'Outflow', 'Inflow', 'Net flow (out - in)', 'Required (RHS)', 'Description'], 1):
    c = wb2.cell(1, j, h); c.font = B; c.fill = hdr
for i, nd in enumerate(S, 2):
    wb2.cell(i, 1, nd).font = F
    wb2.cell(i, 2, f'=SUMIF(Network!$A$2:$A${last},A{i},Network!$E$2:$E${last})').font = F
    wb2.cell(i, 3, f'=SUMIF(Network!$B$2:$B${last},A{i},Network!$E$2:$E${last})').font = F
    wb2.cell(i, 4, f'=B{i}-C{i}').font = F
    c = wb2.cell(i, 5, 1 if nd == s else -1 if nd == t else 0); c.font = BL
    wb2.cell(i, 6, desc[nd]).font = F
for col, w in zip('ABCDEF', [12, 10, 10, 18, 15, 50]): wb2.column_dimensions[col].width = w
wd = wb.create_sheet('Dijkstra')
wd.cell(1, 1, 'Dijkstra by hand: each iteration makes the closest tentative point permanent and updates its neighbours.').font = B
lab = {s: 0.0}; pred = {s: None}; perm = set()
for j, h in enumerate(['Iter', 'Made permanent', 'Label (s)', 'From'] + S, 1):
    c = wd.cell(3, j, h); c.font = B; c.fill = hdr; c.alignment = Alignment(text_rotation=90 if j > 4 else 0, horizontal='center')
r = 4; it = 0
while True:
    cand = [(d, k) for k, d in lab.items() if k not in perm]
    if not cand: break
    d, k = min(cand); perm.add(k); it += 1
    for _, v, e in H.out_edges(k, data=True):
        if v not in perm and d + e['cost'] < lab.get(v, 1e9): lab[v] = d + e['cost']; pred[v] = k
    wd.cell(r, 1, it).font = F; wd.cell(r, 2, k).font = B; wd.cell(r, 3, round(d, 1)).font = F; wd.cell(r, 4, pred[k] or '-').font = F
    for j, nd in enumerate(S, 5):
        if nd in lab:
            c = wd.cell(r, j, 'P' if nd in perm and nd != k else round(lab[nd], 1)); c.font = B if nd == k else F; c.alignment = Alignment(horizontal='center')
            if nd == k: c.fill = yel
    r += 1
    if k == t: break
wd.cell(r + 1, 1, f'Destination {t} made permanent at {best:.1f} s. Trace back through the From column:').font = B
wd.cell(r + 2, 1, '  ' + '  ->  '.join(path)).font = F
wd.cell(r + 3, 1, 'Cells show tentative labels after each iteration; P = already permanent; yellow = point made permanent in that row.').font = F
for col, w in zip('ABCD', [6, 15, 9, 11]): wd.column_dimensions[col].width = w
for j in range(5, 5 + len(S)): wd.column_dimensions[wd.cell(3, j).column_letter].width = 6.5
wd.row_dimensions[3].height = 75
wp = wb.create_sheet('Points')
for j, h in enumerate(['Code', 'Building', 'Floor', 'Type', 'Description'], 1): c = wp.cell(1, j, h); c.font = B; c.fill = hdr
for i, nd in enumerate(S, 2):
    a = G.nodes[nd]
    for j, v in enumerate([nd, a['building'], a['floor'], a['type'], a['description']], 1): wp.cell(i, j, v).font = F
for col, w in zip('ABCDE', [12, 10, 7, 10, 50]): wp.column_dimensions[col].width = w
names = {'solver_opt': 'Network!$H$2', 'solver_typ': '2', 'solver_adj': f'Network!$E$2:$E${last}', 'solver_num': '1',
 'solver_lhs1': f'Balance!$D$2:$D${len(S)+1}', 'solver_rel1': '2', 'solver_rhs1': f'Balance!$E$2:$E${len(S)+1}',
 'solver_eng': '2', 'solver_neg': '1', 'solver_ver': '3', 'solver_lin': '1', 'solver_val': '0'}
for k, v in names.items(): ws.defined_names[k] = DefinedName(k, attr_text=v)
wb.save(os.path.join(HERE, 'worked_example_solver.xlsx'))
print(f'{best:.1f} s, {it} iterations:', ' -> '.join(path))
