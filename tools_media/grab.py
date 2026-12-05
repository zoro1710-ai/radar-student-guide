import cv2,sys
S=sys.argv[1]
vids={"a":"44","b":"46","c":"47"}
want={"a":[1.4,7.1,12.7,21.2,29.7],"b":[3.1,9.7,19.7],"c":[1.3,6.4,16.7,24.4]}
for tag,t in want.items():
    c=cv2.VideoCapture(f"C:/Users/HP/Downloads/WhatsApp Video 2026-12-04 at 12.50.{vids[tag]} PM.mp4")
    for s in t:
        c.set(cv2.CAP_PROP_POS_MSEC,s*1000); ok,f=c.read()
        cv2.imwrite(f"{S}/f/{tag}_{s}.png",f)
