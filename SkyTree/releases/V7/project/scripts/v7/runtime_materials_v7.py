"""Small original repeatable material textures for the V7 game exports.

No photographs, third-party texture libraries, AI images or online dependencies
are used. Linear modulation is encoded as sRGB for standard glTF base-colour
textures. These maps describe restrained surface variation; they never contain
painted lighting, titles or source-film pixels.
"""
from functools import lru_cache
import math
import re
import struct
import zlib
import numpy as np

FAMILIES = {
    'opaque': {'roughness': .83, 'metallic': 0., 'code': 0},
    'wood': {'roughness': .76, 'metallic': 0., 'code': 1},
    'bark': {'roughness': .92, 'metallic': 0., 'code': 2},
    'linen': {'roughness': .96, 'metallic': 0., 'code': 3},
    'wicker': {'roughness': .88, 'metallic': 0., 'code': 4},
    'ceramic': {'roughness': .43, 'metallic': 0., 'code': 5},
    'paper': {'roughness': .92, 'metallic': 0., 'code': 6},
    'leaf': {'roughness': .78, 'metallic': 0., 'code': 7},
    'plaster': {'roughness': .94, 'metallic': 0., 'code': 8},
    'metal': {'roughness': .49, 'metallic': .68, 'code': 9},
    'glass': {'roughness': .16, 'metallic': 0., 'code': 10},
    'light': {'roughness': .62, 'metallic': 0., 'code': 11},
    'ground': {'roughness': .96, 'metallic': 0., 'code': 12},
    'stone': {'roughness': .89, 'metallic': 0., 'code': 13},
}
TEXTURED = {'wood', 'bark', 'linen', 'wicker', 'ceramic', 'paper', 'plaster', 'stone'}
TEXTURE_SIZES = {'mobile': 256, 'standard': 512, 'high': 1024, 'ultra': 1024}
PORTRAIT_TEXTURE_SIZES = {'mobile': 256, 'standard': 512, 'high': 512, 'ultra': 512}


def portrait_index(name):
    """Only the four native first-party schematic canvases use this recipe."""
    match = re.fullmatch(r'V7I_Portrait_(0[0-3])(?:\.\d{3})?', name)
    return int(match[1]) if match else None


def portrait_texture_bytes(index, size):
    """Rasterize rebuild_interior_v7._portrait_material without changing it.

    All palette values and ordered ellipses are the native shader's linear
    colours and Generated X/Z coordinates. PNG row zero is the upper edge;
    exported glTF UV V is 1 - Generated Z. Two-by-two pixel integration gives
    deterministic edge antialiasing before the standard sRGB encoding.
    No photographs, source-film pixels or painted lighting are involved.
    """
    backgrounds = [(.48,.42,.26),(.56,.45,.28),(.47,.41,.30),(.55,.47,.33)]
    bodies = [(.12,.25,.35),(.28,.15,.06),(.13,.22,.29),(.42,.23,.07)]
    heads = [(.21,.35,.47),(.38,.26,.14),(.28,.35,.38),(.48,.39,.23)]
    index = int(index)
    if not 0 <= index < 4:
        raise ValueError('The native V7 portrait recipe contains exactly four canvases.')
    samples = 2
    grid = (np.arange(size*samples,dtype=np.float64)+.5)/(size*samples)
    x,z = np.meshgrid(grid,1.-grid)
    linear = np.empty((size*samples,size*samples,3),dtype=np.float64)
    linear[:] = backgrounds[index]
    ellipses = [
        (.5,.16,.34,.26,bodies[index]),
        (.5,.58,.29,.27,heads[index]),
        (.5,.45,.265,.16,(.79,.70,.48)),
        (.50,.50,.09,.085,(.48,.045,.023)),
        (.38,.63,.026,.045,(.025,.018,.012)),
        (.63,.63,.026,.045,(.025,.018,.012)),
    ]
    if index == 1:
        ellipses.append((.5,.80,.28,.09,(.50,.31,.08)))
    for cx,cz,rx,rz,colour in ellipses:
        mask=((x-cx)/rx)**2+((z-cz)/rz)**2 < 1.
        linear[mask] = colour
    linear=linear.reshape(size,samples,size,samples,3).mean(axis=(1,3))
    linear=np.clip(linear,0.,1.)
    encoded=np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)
    return _png(np.rint(encoded*255).astype(np.uint8))

def family(name, material=None):
    if material and material.get('v7_main_tree_leaf'):
        return 'leaf'
    explicit = str(material.get('v7_material_family', material.get('v6_material_family',''))) if material else ''
    aliases = {'cloth':'linen', 'fabric':'linen', 'leaves':'leaf', 'foliage':'leaf',
               'pottery':'ceramic', 'plaster_wall':'plaster', 'leather':'linen'}
    explicit = aliases.get(explicit, explicit)
    if explicit in FAMILIES:
        return explicit
    low = name.lower()
    rules = (
        ('light', ('emission','glow','lamp_light','lantern_light','lamp_globe')),
        ('glass', ('glass','window_pane')),
        ('metal', ('metal','brass','bronze','gold','iron','steel','copper')),
        ('bark', ('bark','trunk','root_wood')),
        ('linen', ('linen','fabric','cloth','cushion','upholstery','rug','carpet','curtain','sofa')),
        ('wicker', ('wicker','rattan','basket','rope','straw')),
        ('ceramic', ('ceramic','pottery','porcelain','glaze','terracotta')),
        ('paper', ('paper','book','page','parchment')),
        ('leaf', ('leaf','foliage','petal','flower','plant_green')),
        ('plaster', ('plaster','wall_warm','interior_wall','chalk','cream_wall')),
        ('ground', ('ground','grass','soil','earth','mud','field','terrain','meadow')),
        ('stone', ('stone','rock','pebble','slate','clay_tile','roof_tile')),
        ('wood', ('wood','timber','oak','cedar','walnut','plank','furniture','door','frame','beam','shelf')),
    )
    for result, words in rules:
        if any(word in low for word in words):
            return result
    return 'opaque'

def _png(pixels):
    height, width, channels = pixels.shape
    def chunk(kind, data):
        return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    scan = b''.join(b'\0'+pixels[y].tobytes() for y in range(height))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan,7))+chunk(b'IEND',b'')

@lru_cache(maxsize=64)
def texture_bytes(kind, size):
    """Return an original tile with material-scale, modest coherent variation."""
    if kind.startswith('portrait_'):
        return portrait_texture_bytes(int(kind.split('_')[1]),size)
    u,v=np.meshgrid(np.arange(size,dtype=np.float64)/size,np.arange(size,dtype=np.float64)/size)
    t=math.tau
    broad=np.sin(t*u)*np.cos(t*v)+.35*np.sin(t*(3*u+2*v))
    if kind=='wood':
        warp=.75*np.sin(t*u)+.22*np.sin(t*3*u)+.10*np.sin(t*(u+v))
        grain=np.sin(t*8*v+warp)
        fine=np.sin(t*47*v+warp*2.8)
        pores=np.maximum(0,np.sin(t*23*v+.2*np.sin(t*2*u)))**18
        tone=.89+.075*grain+.018*fine-.035*pores+.012*broad
    elif kind=='bark':
        warp=.22*np.sin(t*u)+.13*np.sin(t*3*u)
        ridges=np.sin(t*9*v+warp)
        furrow=np.maximum(0,-ridges)**5
        tone=.92-.21*furrow+.025*np.sin(t*(3*u+23*v))+.015*broad
    elif kind=='linen':
        warp=np.sin(t*32*u);weft=np.sin(t*32*v)
        tone=.94+.024*warp+.024*weft+.012*warp*weft+.010*broad
    elif kind=='wicker':
        warp=np.sin(t*12*u);weft=np.sin(t*12*v)
        checker=np.sign(warp)*np.sign(weft)
        tone=.88+.055*np.abs(warp)+.045*np.abs(weft)+.022*checker+.012*broad
    elif kind=='ceramic':
        # Uneven hand-dipped clay/glaze, with no glossy plastic stippling.
        tone=.95+.019*broad+.010*np.sin(t*7*u)*np.cos(t*11*v)
    elif kind=='paper':
        tone=.965+.012*np.sin(t*31*v)+.009*broad
    elif kind=='plaster':
        tone=.955+.016*broad+.012*np.sin(t*(9*u+7*v))*np.sin(t*(5*u-11*v))
    elif kind=='stone':
        tone=.93+.032*broad+.014*np.sin(t*(13*u+5*v))
    else:
        tone=np.ones_like(u)
    linear=np.clip(tone,.58,1.)
    encoded=np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)
    rgb=np.repeat(np.rint(encoded*255).astype(np.uint8)[:,:,None],3,axis=2)
    return _png(rgb)

def projected_uv(positions, triangles, kind, material_kinds):
    """Corner UVs in metres; no repeated texture may distort a real opening."""
    p=positions[triangles]
    normals=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    axis=np.argmax(np.abs(normals),axis=1)
    uv=np.zeros((len(triangles),3,2),dtype=np.float32)
    for a in range(3):
        mask=axis==a
        # On vertical faces the first coordinate follows the wood's vertical
        # grain; on horizontal surfaces it follows the long plan direction.
        dims=(2,1) if a==0 else (2,0) if a==1 else (0,1)
        uv[mask]=p[mask][:,:,dims]*np.array([.52,1.6],dtype=np.float32)
    for name, scale in [('linen',3.),('wicker',2.1),('paper',1.5),('plaster',.7),('ceramic',2.),('stone',.6)]:
        mask=material_kinds==name
        if np.any(mask):uv[mask]*=scale
    mask=material_kinds=='bark'
    if np.any(mask):
        q=p[mask]
        uv[mask,:,0]=q[:,:,2]*.45
        uv[mask,:,1]=np.arctan2(q[:,:,1],q[:,:,0])/(2*math.pi)*7.
        # Keep local UV interpolation from crossing the cylindrical seam.
        arr=uv[mask,:,1]
        span=arr.max(axis=1)-arr.min(axis=1)
        seam=span>3.5
        arr[seam]=np.where(arr[seam]<0,arr[seam]+7.,arr[seam])
        uv[mask,:,1]=arr
    return uv
