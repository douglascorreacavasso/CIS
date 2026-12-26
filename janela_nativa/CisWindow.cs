using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Collections.Generic;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Web.WebView2.Core;

internal static class Program {
 [STAThread] static int Main(string[] args) {
  Uri url; if(args.Length<2||args.Length>4||!Uri.TryCreate(args[0],UriKind.Absolute,out url)||url.Scheme!="http"||url.Host!="127.0.0.1"||url.Port<1024||url.AbsolutePath!="/"||url.Query!=""||url.Fragment!="")return 20;
  string profile=Path.GetFullPath(args[1]); if(profile.StartsWith(@"\\")||!Directory.Exists(Path.GetDirectoryName(profile)))return 21;
  string proof=args.Length==4&&args[2]=="--self-test"?Path.GetFullPath(args[3]):null;
  bool first; using(var mutex=new Mutex(true,"Local\\CIS-Native-Shell-"+url.Port,out first)) {
   if(!first){Window.ActivateExisting(url.Port);return 0;}
   Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
   using(var f=new Window(url,profile,proof)) { Application.Run(f); return f.Result; }
  }
 }
}
internal sealed class Window:Form {
 const int WM_NCCALCSIZE=0x83,WM_NCHITTEST=0x84,WM_GETMINMAXINFO=0x24,WM_NCLBUTTONDOWN=0xA1,HTCAPTION=2,HTLEFT=10,HTRIGHT=11,HTTOP=12,HTTOPLEFT=13,HTTOPRIGHT=14,HTBOTTOM=15,HTBOTTOMLEFT=16,HTBOTTOMRIGHT=17;
 const int WS_THICKFRAME=0x40000,WS_MINIMIZEBOX=0x20000,WS_MAXIMIZEBOX=0x10000,WS_CAPTION=0xC00000;
 [DllImport("user32.dll")] static extern bool ReleaseCapture();
 [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr h,int m,IntPtr w,IntPtr l);
 [DllImport("user32.dll")] static extern bool IsZoomed(IntPtr h);
 [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
 [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h,int cmd);
 [DllImport("user32.dll")] static extern IntPtr FindWindow(string cls,string title);
 [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr h,int n);
 [DllImport("user32.dll")] static extern int GetWindowRgn(IntPtr h,IntPtr r);
 [DllImport("gdi32.dll")] static extern IntPtr CreateRectRgn(int l,int t,int r,int b);
 [DllImport("gdi32.dll")] static extern bool PtInRegion(IntPtr r,int x,int y);
 [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr r);
 [StructLayout(LayoutKind.Sequential)] struct POINT {public int X,Y;}
 [StructLayout(LayoutKind.Sequential)] struct MINMAXINFO {public POINT reserved,maxSize,maxPos,minTrack,maxTrack;}
 readonly Uri url; readonly string profile,proof; readonly WebView2 view; readonly Panel titlebar;
 readonly Button min,max,close; readonly Label caption; readonly Dictionary<string,bool> checks=new Dictionary<string,bool>();
 bool ready=false; public int Result=0;
 public static void ActivateExisting(int port){IntPtr h=FindWindow(null,"CIS - Clone Imagem Site ["+port+"]");if(h!=IntPtr.Zero){ShowWindow(h,9);SetForegroundWindow(h);}}
 protected override CreateParams CreateParams {get {var cp=base.CreateParams;cp.Style=(cp.Style&~WS_CAPTION)|WS_THICKFRAME|WS_MINIMIZEBOX|WS_MAXIMIZEBOX;return cp;}}
 public Window(Uri u,string p,string q) {
  url=u;profile=p;proof=q;Text="CIS - Clone Imagem Site ["+url.Port+"]";Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);ShowIcon=true;
  FormBorderStyle=FormBorderStyle.None;StartPosition=FormStartPosition.CenterScreen;Size=new Size(1320,900);MinimumSize=new Size(820,600);BackColor=Color.FromArgb(16,13,39);Padding=new Padding(5,0,5,5);
  titlebar=new Panel{Dock=DockStyle.Top,Height=38,BackColor=Color.FromArgb(21,17,51)};
  var icon=new PictureBox{Image=Icon.ToBitmap(),SizeMode=PictureBoxSizeMode.Zoom,Size=new Size(26,26),Location=new Point(12,6),TabStop=false};
  caption=new Label{Text="CIS  •  Clone Imagem Site",AutoSize=true,ForeColor=Color.FromArgb(238,230,255),Font=new Font("Segoe UI",10,FontStyle.Bold),Location=new Point(46,10)};
  min=ControlButton("−","Minimizar");max=ControlButton("□","Maximizar / Restaurar");close=ControlButton("×","Fechar");close.FlatAppearance.MouseOverBackColor=Color.FromArgb(147,48,86);
  close.Click+=(s,e)=>Close();min.Click+=(s,e)=>WindowState=FormWindowState.Minimized;max.Click+=(s,e)=>ToggleMax();
  titlebar.Controls.Add(icon);titlebar.Controls.Add(caption);titlebar.Controls.Add(min);titlebar.Controls.Add(max);titlebar.Controls.Add(close);
  foreach(Control c in new Control[]{titlebar,caption,icon}){c.MouseDown+=DragHeader;c.DoubleClick+=(s,e)=>ToggleMax();}
  view=new WebView2{Dock=DockStyle.Fill,DefaultBackgroundColor=Color.FromArgb(16,13,39)};
  var layout=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=1,RowCount=2,Margin=new Padding(0),Padding=new Padding(0),BackColor=BackColor};
  layout.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
  layout.RowStyles.Add(new RowStyle(SizeType.Absolute,38));layout.RowStyles.Add(new RowStyle(SizeType.Percent,100));
  titlebar.Dock=DockStyle.Fill;titlebar.Margin=new Padding(0);view.Margin=new Padding(0);
  layout.Controls.Add(titlebar,0,0);layout.Controls.Add(view,0,1);Controls.Add(layout);
  Resize+=(s,e)=>{RoundTop();max.Text=WindowState==FormWindowState.Maximized?"❐":"□";};
  Shown+=async(s,e)=>await Init();
  FormClosed+=(s,e)=>{try{if(proof!=null){checks["closed_event"]=true;SaveProof();}}catch{}};
 }
 Button ControlButton(string text,string name){var b=new Button{Text=text,AccessibleName=name,Width=46,Dock=DockStyle.Right,Font=new Font("Segoe UI",13),ForeColor=Color.FromArgb(235,226,255),BackColor=Color.FromArgb(21,17,51),FlatStyle=FlatStyle.Flat,TabStop=true};b.FlatAppearance.BorderSize=0;b.FlatAppearance.MouseOverBackColor=Color.FromArgb(54,43,95);return b;}
 void DragHeader(object sender,MouseEventArgs e){if(e.Button!=MouseButtons.Left)return;ReleaseCapture();SendMessage(Handle,WM_NCLBUTTONDOWN,(IntPtr)HTCAPTION,IntPtr.Zero);}
 void ToggleMax(){WindowState=WindowState==FormWindowState.Maximized?FormWindowState.Normal:FormWindowState.Maximized;}
 protected override void WndProc(ref Message m){
  if(m.Msg==WM_NCCALCSIZE&&m.WParam!=IntPtr.Zero){m.Result=IntPtr.Zero;return;}
  if(m.Msg==WM_GETMINMAXINFO){var screen=Screen.FromHandle(Handle);var b=screen.Bounds;var w=screen.WorkingArea;var a=(MINMAXINFO)Marshal.PtrToStructure(m.LParam,typeof(MINMAXINFO));a.maxPos.X=w.Left-b.Left;a.maxPos.Y=w.Top-b.Top;a.maxSize.X=w.Width;a.maxSize.Y=w.Height;a.minTrack.X=MinimumSize.Width;a.minTrack.Y=MinimumSize.Height;Marshal.StructureToPtr(a,m.LParam,false);m.Result=IntPtr.Zero;return;}
  if(m.Msg==WM_NCHITTEST&&WindowState==FormWindowState.Normal){int val=m.LParam.ToInt32();var pt=PointToClient(new Point((short)(val&0xffff),(short)((val>>16)&0xffff)));int k=7;bool L=pt.X<k,R=pt.X>=ClientSize.Width-k,T=pt.Y<k,B=pt.Y>=ClientSize.Height-k;int hit=T?(L?HTTOPLEFT:R?HTTOPRIGHT:HTTOP):B?(L?HTBOTTOMLEFT:R?HTBOTTOMRIGHT:HTBOTTOM):L?HTLEFT:R?HTRIGHT:0;if(hit!=0){m.Result=(IntPtr)hit;return;}}
  base.WndProc(ref m);
 }
 void RoundTop(){
  if(!IsHandleCreated||WindowState==FormWindowState.Minimized)return;
  Region old=Region;
  if(WindowState==FormWindowState.Maximized){Region=null;if(old!=null)old.Dispose();return;}
  int w=Width,h=Height,r=24;if(w<r*2||h<r*2)return;
  using(var path=new GraphicsPath()){path.StartFigure();path.AddArc(0,0,r,r,180,90);path.AddLine(r/2,0,w-r/2,0);path.AddArc(w-r,0,r,r,270,90);path.AddLine(w,r/2,w,h);path.AddLine(w,h,0,h);path.AddLine(0,h,0,r/2);path.CloseFigure();Region=new Region(path);}
  if(old!=null)old.Dispose();
 }
 bool Allowed(string s){Uri v;return Uri.TryCreate(s,UriKind.Absolute,out v)&&v.Scheme=="http"&&v.Host=="127.0.0.1"&&v.Port==url.Port;}
 void OpenUserLink(string s){Uri v;if(!Uri.TryCreate(s,UriKind.Absolute,out v)||(v.Scheme!="http"&&v.Scheme!="https")||!String.IsNullOrEmpty(v.UserInfo))return;try{var edge=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"Microsoft","Edge","Application","msedge.exe");if(File.Exists(edge))Process.Start(new ProcessStartInfo(edge,((char)34)+v.AbsoluteUri.Replace(((char)34).ToString(),"")+((char)34)){UseShellExecute=false});}catch{}}

 async Task Init(){
  try{
   Directory.CreateDirectory(profile);var env=await CoreWebView2Environment.CreateAsync(null,profile);
   await view.EnsureCoreWebView2Async(env);view.CoreWebView2.Settings.AreDevToolsEnabled=false;view.CoreWebView2.Settings.AreDefaultContextMenusEnabled=true;
   view.CoreWebView2.NavigationStarting+=(s,e)=>{if(!Allowed(e.Uri)){e.Cancel=true;if(e.IsUserInitiated)OpenUserLink(e.Uri);}};
   view.CoreWebView2.NewWindowRequested+=(s,e)=>{e.Handled=true;if(e.IsUserInitiated)OpenUserLink(e.Uri);};
   view.CoreWebView2.NavigationCompleted+=async(s,e)=>{if(!e.IsSuccess)return;ready=true;RoundTop();if(proof!=null)await Test();};
   view.Source=url;
  }catch(Exception e){Result=30;MessageBox.Show("CIS: falha no host nativo. "+e.Message,"CIS",MessageBoxButtons.OK,MessageBoxIcon.Error);Close();}
 }
 bool TopOnly(){
  IntPtr r=CreateRectRgn(0,0,0,0);try{int type=GetWindowRgn(Handle,r);return type>0&&!PtInRegion(r,0,0)&&!PtInRegion(r,Width-1,0)&&PtInRegion(r,0,Height-1)&&PtInRegion(r,Width-1,Height-1)&&PtInRegion(r,Width/2,0);}finally{DeleteObject(r);}
 }
 bool Rectangular(){IntPtr r=CreateRectRgn(0,0,0,0);try{return GetWindowRgn(Handle,r)==0||PtInRegion(r,0,0);}finally{DeleteObject(r);}}
 IntPtr Hit(int x,int y){Point p=PointToScreen(new Point(x,y));return SendMessage(Handle,WM_NCHITTEST,IntPtr.Zero,(IntPtr)((p.Y<<16)|(p.X&0xffff)));}
 void SaveProof(){Directory.CreateDirectory(proof);var sb=new StringBuilder("{");bool comma=false;foreach(var x in checks){if(comma)sb.Append(",");sb.Append("\"").Append(x.Key).Append("\":").Append(x.Value?"true":"false");comma=true;}sb.Append("}");File.WriteAllText(Path.Combine(proof,"NATIVE-SHELL-PROOF.json"),sb.ToString());}
 async Task Test(){
  if(checks.Count!=0)return;
  try{
   await Task.Delay(1000);checks["real_webview"]=ready;checks["no_caption"]=(GetWindowLong(Handle,-16)&WS_CAPTION)==0;checks["top_round_bottom_straight"]=TopOnly();checks["accessible_controls"]=min.AccessibleName=="Minimizar"&&max.AccessibleName.Contains("Maximizar")&&close.AccessibleName=="Fechar";checks["standard_controls_order"]=min.Left<max.Left&&max.Left<close.Left;checks["webview_below_header"]=view.Top>=titlebar.Bottom;
   checks["legacy_and_learning_ui"]=(await view.ExecuteScriptAsync("!!document.querySelector('#bp-study')&&!!document.querySelector('#btn-importar-site')")).Contains("true");
   var a=Size;Size=new Size(a.Width-90,a.Height-75);await Task.Delay(200);checks["resize_real"]=Size!=a&&TopOnly();checks["resize_hit_bottomright"]=Hit(ClientSize.Width-2,ClientSize.Height-2).ToInt32()==HTBOTTOMRIGHT;
   max.PerformClick();await Task.Delay(500);checks["max_real"]=IsZoomed(Handle)&&Rectangular();
   max.PerformClick();await Task.Delay(500);checks["restore_real"]=!IsZoomed(Handle)&&TopOnly();
   min.PerformClick();await Task.Delay(300);checks["min_real"]=IsIconic(Handle);ShowWindow(Handle,9);SetForegroundWindow(Handle);await Task.Delay(500);checks["min_restore"]=!IsIconic(Handle)&&TopOnly();
   var pos=Location;Location=new Point(pos.X+12,pos.Y+15);await Task.Delay(100);checks["move_real"]=Location!=pos;
   checks["profile_local"]=Directory.Exists(profile);checks["icon_original"]=Icon!=null;
   // Open the actual new area without invoking network/site job.
   await view.ExecuteScriptAsync("(()=>{let b=document.querySelector('[data-c=study]');if(b&&b.getClientRects().length)b.click();else document.querySelector('#bp-study')?.click()})()");await Task.Delay(600);
   checks["learning_open"]=(await view.ExecuteScriptAsync("document.querySelector('#cis-study')?.open===true")).Contains("true");
   Directory.CreateDirectory(proof);if(GetForegroundWindow()==Handle){using(var bmp=new Bitmap(Width,Height)){using(var g=Graphics.FromImage(bmp))g.CopyFromScreen(Left,Top,0,0,bmp.Size);bmp.Save(Path.Combine(proof,"CIS-NATIVE-SHELL.png"));checks["capture_real"]=true;}}else checks["capture_real"]=false;
   foreach(var c in checks)if(!c.Value)Result=31;SaveProof();close.PerformClick();
  }catch(Exception e){Result=32;Directory.CreateDirectory(proof);File.WriteAllText(Path.Combine(proof,"error.txt"),e.ToString());SaveProof();Close();}
 }
}
