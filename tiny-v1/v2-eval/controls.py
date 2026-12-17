from binding import *
m=Tiny(str(bot/'me.safetensors')).eval()
for prefix in (False,True):
 for kind in ('real','unrelated'):
  top=raw=centered=0
  for title,vals,stmt,q,stem in groups:
   names=vals.split()
   x=pack([f'A: {stmt.format(s)}.\nB: okay\nA: '+(q if kind=='real' else 'how was your weekend?')+'\nB:'+(stem if prefix else '') for s in names])
   opts=torch.tensor([tok.encode(' '+v)[0] for v in names])
   z=forward(m,x)
   raw+=(z.argmax(-1)==opts).sum().item()
   r=z-z.mean(0)
   top+=(r.argmax(-1)==opts).sum().item()
   centered+=(r[:,opts].argmax(-1)==torch.arange(10)).sum().item()
  print(kind,prefix,raw,top,centered)
