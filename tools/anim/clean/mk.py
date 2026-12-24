# персонаж + текстуры без анимаций (поза покоя) — для осмотра: mk.py char.glb texdir out.glb
import sys,io
sys.path.insert(0,'/home/claude/mx')
from lib import *; from PIL import Image
from pygltflib import Image as GI,Texture,TextureInfo,NormalMaterialTexture,Sampler
c,t,o=sys.argv[1:4]; g=GLTF2().load(c); b=bytearray(g.binary_blob()); g.animations=[]
def add(p,s,q):
    im=Image.open(p).convert('RGB').resize((s,s),Image.LANCZOS); f=io.BytesIO(); im.save(f,'JPEG',quality=q)
    while len(b)%4: b.append(0)
    g.bufferViews.append(BufferView(buffer=0,byteOffset=len(b),byteLength=len(f.getvalue()))); b.extend(f.getvalue())
    g.images.append(GI(bufferView=len(g.bufferViews)-1,mimeType='image/jpeg')); g.textures.append(Texture(sampler=0,source=len(g.images)-1)); return len(g.textures)-1
g.samplers=[Sampler(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)]
a=add(t+'/texture_pbr_20250901.png',3072,90); n=add(t+'/texture_pbr_20250901_normal.png',2048,90)
m=g.materials[0]; m.pbrMetallicRoughness=PbrMetallicRoughness(baseColorFactor=[1,1,1,1],baseColorTexture=TextureInfo(index=a),metallicFactor=0.0,roughnessFactor=0.78); m.normalTexture=NormalMaterialTexture(index=n,scale=1.0); m.extras={}
r=Rig(g); s=0.9606/r.world({},0)('Hips')[1,3]; g.nodes[0].scale=[float(s)]*3
g.buffers[0].byteLength=len(b); g.set_binary_blob(bytes(b)); g.save_binary(o)
