import json,os,sys,subprocess,concurrent.futures as cf
def cu(u,o):
    os.makedirs(os.path.dirname(o),exist_ok=True)
    if not os.path.exists(o) or not os.path.getsize(o): subprocess.run(['curl','-sf','-m','180','-o',o,u],check=False)
def api(a): return json.loads(subprocess.run(['curl','-s','-m','60','https://api.polyhaven.com/files/'+a],capture_output=True).stdout)
def tex(a):
    f=api(a)
    for k in('Diffuse','nor_gl','Rough'):
        if k in f: cu(f[k]['1k']['jpg']['url'],f'tex/{a}/{k}.jpg')
def model(a):
    g=api(a)['gltf']['1k']['gltf']; cu(g['url'],f'mod/{a}/{a}.gltf')
    for p,v in g['include'].items(): cu(v['url'],f'mod/{a}/{p}')
def hdr(a):
    f=api(a); cu(f['hdri']['2k']['hdr']['url'],f'hdr/{a}_2k.hdr'); cu(f['tonemapped']['url'],f'hdr/{a}.jpg')
T='laminate_floor_02 hinoki_planks beige_wall_001 painted_plaster_wall stacked_stone_wall rustic_stone_wall rock_wall_10 stone_wall_04 plastered_stone_wall long_white_tiles large_grey_tiles interior_tiles oak_veneer_01 grey_oak_veneer_01 marble_01 concrete_floor_02 concrete_wall_008 curly_teddy_natural rough_linen wool_boucle poly_wool_herringbone brown_planks_05 dark_wooden_planks slate_floor_02 granite_tile_03 weathered_brown_planks'.split()
M='mid_century_lounge_chair modern_arm_chair_01 modern_coffee_table_01 modern_wooden_cabinet modern_ceiling_lamp_01 desk_lamp_arm_01 wicker_basket_01 wicker_basket_02 potted_plant_01 potted_plant_02 potted_plant_04 ceramic_vase_01 ceramic_vase_02 ceramic_vase_03 wooden_bowl_01 wooden_cutting_board decorative_book_set_01 wine_bottles_01 steel_frame_shelves_01 wooden_display_shelves_01 side_table_01 wooden_stool_01 food_pears_asian_01 hanging_picture_frame_01 wooden_lantern_01 metal_tool_chest cardboard_box_01 wooden_crate_01 coffee_table_round_01 wooden_table_02 side_table_tall_01'.split()
H='lago_disola snowy_field'.split()
with cf.ThreadPoolExecutor(8) as x:
    r=[x.submit(tex,a) for a in T]+[x.submit(model,a) for a in M]+[x.submit(hdr,a) for a in H]
    for i,q in enumerate(r):
        try:q.result()
        except Exception as e: print((T+M+H)[i],repr(e))
