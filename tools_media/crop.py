import cv2,numpy as np,sys
S,O=sys.argv[1],sys.argv[2]
names={"a_1.4":"uniflash_1_ti_site","a_7.1":"uniflash_2_downloads","a_12.7":"uniflash_3_options","a_21.2":"uniflash_4_windows","a_29.7":"uniflash_5_downloading",
"b_3.1":"sdk_1_downloads","b_9.7":"sdk_2_windows","b_19.7":"sdk_3_downloading",
"c_1.3":"cp210x_1_site","c_6.4":"cp210x_2_downloads","c_16.7":"cp210x_3_driver","c_24.4":"cp210x_4_downloaded"}
for k,v in names.items():
    f=cv2.imread(f"{S}/f/{k}.png")
    g=f.mean(axis=(1,2)); rows=np.where(g>8)[0]
    f=f[rows[0]:rows[-1]+1]
    f=cv2.resize(f,(1400,int(f.shape[0]*1400/f.shape[1])),interpolation=cv2.INTER_AREA)
    cv2.imwrite(f"{O}/{v}.jpg",f,[cv2.IMWRITE_JPEG_QUALITY,88])
    print(v,f.shape)
