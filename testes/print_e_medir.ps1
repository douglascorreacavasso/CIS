param([string]$id = "20261109_051800_teste_v3")
$py = "C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\.venv\Scripts\python.exe"
$p = "C:\Users\Douglas\Downloads\NERAEL_CLONE\saidas\$id"
$png = "C:\Users\Douglas\Downloads\NERAEL_CLONE\testes\esferas_svg\tom.png"
if (Test-Path $png) { Remove-Item $png }
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
& $edge --headless=new --disable-gpu --hide-scrollbars "--user-data-dir=$env:TEMP\edge_perfil_tom" --window-size=1672,941 --virtual-time-budget=8000 "--screenshot=$png" "http://127.0.0.1:8765/saidas/$id/index.html?parado=1" 2>&1 | Out-Null
& $py "C:\Users\Douglas\Downloads\NERAEL_CLONE\testes\medir_tom.py" $p $png
& $py -c "
import cv2,numpy as np,sys
o=cv2.imread(sys.argv[1]+r'\assets\original.jpg'); s=cv2.imread(sys.argv[2]); s=cv2.resize(s,(o.shape[1],o.shape[0]))
c=lambda im: im[int(0.2*im.shape[0]):int(0.62*im.shape[0]), int(0.1*im.shape[1]):int(0.9*im.shape[1])]
cv2.imwrite(r'C:\Users\Douglas\Downloads\NERAEL_CLONE\testes\esferas_svg\tom_compara.jpg', cv2.resize(np.vstack([c(o),c(s)]),None,fx=0.75,fy=0.75))
" $p $png


