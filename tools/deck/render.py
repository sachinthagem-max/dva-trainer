import json
d=open('/home/user/build/data.json').read().replace('</','<\\/')
t=open('/home/user/build/palace_template.html').read().replace('/*DATA*/',d)
import os; os.makedirs('/home/user/out',exist_ok=True)
open('/home/user/out/palace.html','w').write(t)
print(len(t))
