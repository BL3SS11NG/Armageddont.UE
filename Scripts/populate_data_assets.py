"""Run inside Unreal Editor's Python interpreter for this project.

Uses the existing PrimaryDataAsset Blueprint classes, enum assets and GameMode.
Only the approved data, Icon fields and AllCatastrophes catalogue are changed.
"""
import json
from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
BALANCE = json.loads((ROOT / 'Scripts/Data/balance_2026-12-09.json').read_text(encoding='utf-8'))
BASE = '/Game/Root/Blueprints'
EAL = unreal.EditorAssetLibrary
BEL = unreal.BlueprintEditorLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def load(path):
    obj = unreal.load_asset(path)
    require(obj is not None, 'Missing asset: ' + path)
    return obj

def add_icon_field(bp):
    names = set(BEL.list_member_variable_names(bp, False))
    if 'Icon' not in names:
        pin_type = BEL.get_object_reference_type(unreal.Texture2D.static_class())
        require(BEL.add_member_variable(bp, 'Icon', pin_type), 'Cannot add Icon: ' + bp.get_name())
        BEL.set_blueprint_variable_instance_editable(bp, 'Icon', True)
    require(BEL.compile_blueprint(bp), 'Blueprint compile failed: ' + bp.get_name())

def icon(name):
    path = '/Game/Root/Debug/Icons/T_Debug_' + name
    texture = unreal.load_asset(path) if EAL.does_asset_exist(path) else None
    if texture is None:
        task = unreal.AssetImportTask()
        task.filename = str(ROOT / 'SourceArt/DebugIcons' / ('T_Debug_' + name + '.png'))
        task.destination_path = '/Game/Root/Debug/Icons'
        task.destination_name = 'T_Debug_' + name
        task.automated = True
        task.replace_existing = False
        task.save = False
        TOOLS.import_asset_tasks([task])
        texture = load(path)
    require(isinstance(texture, unreal.Texture2D), 'Invalid icon: ' + name)
    texture.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    texture.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    texture.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
    texture.set_editor_property('srgb', True)
    return texture

def data_asset(folder, name, bp):
    path = folder + '/' + name
    if EAL.does_asset_exist(path):
        asset = load(path)
        require(asset.get_class() == bp.generated_class(), 'Unexpected asset class: ' + path)
        return asset
    factory = unreal.DataAssetFactory()
    factory.set_editor_property('data_asset_class', bp.generated_class())
    asset = TOOLS.create_asset(name, folder, bp.generated_class(), factory)
    require(asset is not None, 'Cannot create asset: ' + path)
    return asset

def main():
    catastrophe_bp = load(BASE + '/Gameplay/Base/B_BaseCatastrophe')
    defence_bp = load(BASE + '/Gameplay/Base/B_BaseDefence')
    gm = load(BASE + '/Base/B_ArmaGameMode')
    resources = unreal.get_default_object(gm.generated_class()).get_editor_property('Resources')
    resource_values = {str(value.get_display_name()): value for value in resources.keys()}
    require(set(resource_values) == {'Metal', 'Filter', 'Electricity'}, 'Unexpected resource enum')
    # The existing sample stores clue values, which registers the Python enum.
    old_sample = BASE + '/Gameplay/Catastrophes/DA_Catastrofe_Ponos'
    corrected_sample = BASE + '/Gameplay/Catastrophes/DA_Catastrophe_Ponos'
    clue_sample = load(old_sample if EAL.does_asset_exist(old_sample) else corrected_sample)
    clue_entries = list(clue_sample.get_editor_property('Clues'))
    require(clue_entries, 'Existing clue enum sample is empty')
    clue_type = type(clue_entries[0])
    clue_values = {name: clue_type.cast(i) for i, name in enumerate(['LowRumble', 'RadioInterference', 'StrangeParticles', 'AnimalEscape'])}
    for name, value in clue_values.items():
        require(str(value.get_display_name()) == name, 'Unexpected clue enum: ' + name)
    add_icon_field(defence_bp)
    add_icon_field(catastrophe_bp)
    changed = [defence_bp, catastrophe_bp, gm]
    defences = {}
    for name, costs in BALANCE['defences'].items():
        asset = data_asset(BASE + '/Gameplay/Defences', 'DA_Defence_' + name, defence_bp)
        texture = icon(name)
        asset.set_editor_property('DisplayDefenceName', unreal.Text(name))
        asset.set_editor_property('ResourcesForCraft', {resource_values[k]: v for k, v in costs.items()})
        asset.set_editor_property('Icon', texture)
        defences[name] = asset
        changed.extend([texture, asset])
    catastrophes = []
    needed_field = next(n for n in BEL.list_member_variable_names(catastrophe_bp, False) if n in ['NeededDefences', 'NedeedDefecnses'])
    for name, row in BALANCE['catastrophes'].items():
        asset = data_asset(BASE + '/Gameplay/Catastrophes', 'DA_Catastrophe_' + name, catastrophe_bp)
        texture = icon(name)
        asset.set_editor_property('CatastropheDisplayName', unreal.Text(name))
        asset.set_editor_property('Clues', {clue_values[c] for c in row['clues']})
        asset.set_editor_property(needed_field, {defences[d]: n for d, n in row['defences'].items()})
        asset.set_editor_property('Icon', texture)
        catastrophes.append(asset)
        changed.extend([texture, asset])
    gm_cdo = unreal.get_default_object(gm.generated_class())
    gm_cdo.set_editor_property('AllCatastrophes', catastrophes)
    # Read back every assigned field before saving any packages.
    for name, asset in defences.items():
        actual = {str(k.get_display_name()): v for k, v in asset.get_editor_property('ResourcesForCraft').items()}
        require(actual == BALANCE['defences'][name], 'Recipe mismatch: ' + name)
        require(asset.get_editor_property('Icon') is not None, 'Missing defence icon: ' + name)
    for asset, (name, row) in zip(catastrophes, BALANCE['catastrophes'].items()):
        require({str(c.get_display_name()) for c in asset.get_editor_property('Clues')} == set(row['clues']), 'Clue mismatch: ' + name)
        actual = {str(d.get_editor_property('DisplayDefenceName')): n for d, n in asset.get_editor_property(needed_field).items()}
        require(actual == row['defences'], 'Defence mismatch: ' + name)
        require(asset.get_editor_property('Icon') is not None, 'Missing catastrophe icon: ' + name)
    require(len(gm_cdo.get_editor_property('AllCatastrophes')) == 6, 'Catalogue must contain six catastrophes')
    require(BEL.compile_blueprint(gm), 'GameMode compilation failed; no data packages saved')
    for obj in changed:
        require(EAL.save_loaded_asset(obj, only_if_is_dirty=False), 'Failed to save: ' + obj.get_path_name())
    (ROOT / 'Saved/Codex/populate_result.json').write_text(json.dumps({'success': True, 'catastrophes': 6, 'defences': 3, 'icons': 9, 'source': BALANCE['source']}, indent=2, ensure_ascii=False), encoding='utf-8')
    unreal.log('CODEX_POPULATE_COMPLETE: 6 catastrophes, 3 defences, 9 icons')

if __name__ == '__main__':
    main()
