import sys, glob
sys.path.insert(0, '/usr/lib/novaos')
import server
out = []
for d in glob.glob('/usr/share/novaos/samples/*.deb'):
    r = server.pkg_install_deb(d)
    out.append('SELFTEST1-INSTALL %s ok=%s apps=%s err=%s' % (d, r.get('ok'), r.get('apps'), r.get('error')))
print('\n'.join(out) or 'SELFTEST1-INSTALL no deb found', flush=True)
