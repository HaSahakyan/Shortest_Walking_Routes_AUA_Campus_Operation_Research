# Shortest walking routes on the AUA campus

IESM 220 Operations Research 1 course project (Fall 2026) by Hasmik Sahakyan, Elen Antapyan and Levon Gevorgyan.

The AUA Main Building, the Paramaz Avedisian Building, the bridge between them and Triangle Park are modelled as a network of 110 points and 378 directed links, each costed in measured seconds. The fastest route for each trip is found with Dijkstra's algorithm and as a linear program (minimum-cost flow), under five scenarios: base, no elevators, bridge closed, elevator queue and peak hour.

Start with [START HERE.md](START%20HERE.md) for the folder guide, how to run the model and the current results.

Quick run:

```
cd Model
pip install -r requirements.txt
python model.py --scenario all
python sensitivity.py
```
