import json, os
from shapely.geometry import shape
NAMES=["Legacy/Frisco","Richardson/Plano","Lewisville/Carrollton","Far North Dallas","Las Colinas","North Fort Worth","Southlake/Westlake","LBJ Freeway","Preston Center","North Central Expressway","West Love Field","Uptown/Turtle Creek","Dallas CBD","Deep Ellum/East Dallas","East Fort Worth","Mid Cities","Fort Worth CBD","West Fort Worth","South Fort Worth","Southwest Dallas"]
ll=json.load(open("dfw_ll.json")); roads=json.load(open("dfw_roads.json")); R2=json.load(open("dfw_roads2.json"))
subs=[]
for i,n in enumerate(NAMES):
    g=ll[str(i)]; polys=[g["coordinates"]] if g["type"]=="Polygon" else g["coordinates"]
    subs.append({"n":n,"p":[[[[round(x,4),round(y,4)] for x,y in r] for r in p] for p in polys]})
def snap(name,lon,lat):
    b=min((((x-lon)**2+(y-lat)**2),x,y) for l in roads[name] for x,y in l); return [b[1],b[2]]
call=[{"t":"s","l":"35W","c":snap("I- 35 W",-97.31,33.02)},{"t":"s","l":"35E","c":snap("I- 35 E",-96.99,33.06)},{"t":"s","l":"635","c":snap("I- 635",-96.70,32.90)},
      {"t":"b","l":"Dallas","c":[-96.7990,32.7700]},{"t":"b","l":"Fort Worth","c":[-97.3310,32.7440]},{"t":"c","l":"DFW Airport","c":[-97.0400,32.8930]}]
json.dump({"subs":subs,"roads":R2["roads"],"outline":R2["outline"],"call":call},open("dfw_page_data.json","w"),separators=(",",":"))
print(os.path.getsize("dfw_page_data.json"), sum(len(r) for s in subs for p in s["p"] for r in p))
