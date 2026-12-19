import dbus,dbus.service,dbus.mainloop.glib,sys
from gi.repository import GLib
dbus.mainloop.glib.DBusGMainLoop(set_as_default=True); bus=dbus.SystemBus(); N="com.gundulabs.Gaze"
pic=open("/w/face.jpg","rb").read(); L=GLib.MainLoop()
class G(dbus.service.Object):
    @dbus.service.method(N,in_signature="s",out_signature="a(subb)")
    def ListFaces(s,u): return [("io",10,False,True)]
    @dbus.service.method(N,in_signature="s")
    def Claim(s,u): pass
    @dbus.service.method(N)
    def Release(s): pass
    @dbus.service.method(N)
    def AuthorizeEnrollment(s): pass
    @dbus.service.method(N)
    def EnrollStop(s): pass
    @dbus.service.method(N,in_signature="s")
    def EnrollStart(s,n): print("enroll",n,flush=True); s.t=0; s.st("look-straight",0); GLib.timeout_add(100,s.tick)
    @dbus.service.signal(N,signature="suubsd")
    def EnrollStatus(s,a,b,c,d,e,f): pass
    @dbus.service.signal(N,signature="ay")
    def PreviewFrame(s,b): pass
    def st(s,p,n,done=False): s.EnrollStatus("x",dbus.UInt32(n),dbus.UInt32(5),done,p,0.0)
    def tick(s):
        s.t+=1; t=s.t          # 0-2 s picture, 2 s hand-over, 3.5 s captured, 4.5 s picture again, 7 s done
        if t<20 or 45<=t<70: s.PreviewFrame(dbus.ByteArray(pic))
        if t==20: s.PreviewFrame(dbus.ByteArray(b"")); print("pause",flush=True)
        if t==35: s.st("look-left",1)
        if t==70: s.st("camera-failed" if "FAIL" in __import__("os").environ else "completed",5,True)
        return t<71
n=dbus.service.BusName(N,bus); G(bus,"/com/gundulabs/Gaze"); L.run()
