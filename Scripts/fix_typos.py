"""Correct spelling through Unreal editor APIs and preserve graph connections."""
import json
from pathlib import Path
import unreal

BEL = unreal.BlueprintEditorLibrary
EAL = unreal.EditorAssetLibrary
ROOT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
BASE = '/Game/Root/Blueprints'

def require(value, message):
    if not value:
        raise RuntimeError(message)

def nodes(bp):
    for graph in BEL.list_graphs(bp):
        editor = unreal.BlueprintGraphEditor.get_graph_editor(graph)
        for node in editor.list_all_nodes():
            yield editor, node

def move_connections(old, new, rename):
    new_pins = {str(p.get_pin_name()): p for p in BEL.list_all_pins(new)}
    for old_pin in BEL.list_all_pins(old):
        old_name = str(old_pin.get_pin_name())
        new_name = rename.get(old_name, old_name)
        require(new_name in new_pins, 'Replacement pin missing: ' + new_name)
        new_pin = new_pins[new_name]
        value = old_pin.get_pin_value()
        if value:
            require(new_pin.set_pin_value(value), 'Cannot transfer literal: ' + old_name)
        for other in list(old_pin.list_connected_pins()):
            old_pin.break_single_pin_link(other)
            require(new_pin.try_create_connection(other), 'Cannot transfer connection: ' + old_name)
    BEL.set_node_pos(new, BEL.get_node_pos(old))

def snapshot(bp, names):
    def norm(s):
        return names.get(str(s), str(s))
    def node_key(graph, node):
        pos = BEL.get_node_pos(node)
        return (norm(graph.get_name()), node.get_class().get_name(), pos.x, pos.y)
    rows = []
    for editor, node in nodes(bp):
        key = node_key(editor.get_graph(), node)
        for pin in BEL.list_all_pins(node):
            links = sorted((node_key(editor.get_graph(), other.get_owning_node()), norm(other.get_pin_name())) for other in pin.list_connected_pins())
            rows.append((key, norm(pin.get_pin_name()), str(pin.get_pin_direction()), pin.get_pin_value(), tuple(links)))
    return sorted(rows)

def replace_local_nodes(editor, old, new):
    for node in list(editor.list_all_nodes()):
        if not any(str(p.get_pin_name()) == old for p in BEL.list_all_pins(node)):
            continue
        kind = node.get_class().get_name()
        if kind == 'K2Node_VariableGet':
            replacement = editor.add_get_local_variable_node(new)
        elif kind == 'K2Node_VariableSet':
            replacement = editor.add_set_local_variable_node(new)
        else:
            continue
        require(replacement is not None, 'Cannot correct local reference: ' + old)
        move_connections(node, replacement, {old: new})
        editor.remove_nodes([node])

def rename_local(bp, editor, old, new):
    if old not in editor.list_local_variable_names():
        return False
    pin_type = editor.get_local_variable_type(old)
    value = editor.get_local_variable_default_value(old)
    require(editor.add_local_variable(new, pin_type, value or ''), 'Cannot correct local: ' + old)
    require(BEL.compile_blueprint(bp), 'Cannot compile added local: ' + new)
    replace_local_nodes(editor, old, new)
    require(editor.remove_local_variable(old), 'Cannot remove misspelled local: ' + old)
    require(BEL.compile_blueprint(bp), 'Cannot compile corrected local: ' + new)
    return True

def refresh_function_calls(bp, graph):
    name = graph.get_name()
    temporary = '_CodexRefresh_' + name
    BEL.rename_graph(graph, temporary)
    require(graph.get_name() == temporary, 'Cannot refresh function references')
    BEL.rename_graph(graph, name)
    require(graph.get_name() == name, 'Cannot restore function name')

def rename_parameter(bp, graph, old, new, output=False):
    editor = unreal.BlueprintGraphEditor.get_graph_editor(graph)
    kind = 'K2Node_FunctionResult' if output else 'K2Node_FunctionEntry'
    source = next((p for n in editor.list_all_nodes() if n.get_class().get_name() == kind for p in BEL.list_all_pins(n) if str(p.get_pin_name()) == old), None)
    if source is None:
        return False
    pin_type = source.get_pin_type()
    if output:
        require(editor.add_graph_output_parameter(new, pin_type) is not None, 'Cannot add corrected output')
    else:
        require(editor.add_graph_input_parameter(new, pin_type, source.get_pin_value()).is_valid(), 'Cannot add corrected input')
    require(BEL.compile_blueprint(bp), 'Cannot compile added parameter: ' + new)
    refresh_function_calls(bp, graph)
    replace_local_nodes(editor, old, new)
    for node_editor, node in list(nodes(bp)):
        node_kind = node.get_class().get_name()
        if node_kind not in [kind, 'K2Node_CallFunction']:
            continue
        pins = {str(p.get_pin_name()): p for p in BEL.list_all_pins(node)}
        if old not in pins:
            continue
        require(new in pins, 'Corrected parameter absent from call site: ' + node.get_name())
        value = pins[old].get_pin_value()
        if value:
            require(pins[new].set_pin_value(value), 'Cannot transfer parameter literal')
        for other in list(pins[old].list_connected_pins()):
            pins[old].break_single_pin_link(other)
            require(pins[new].try_create_connection(other), 'Cannot transfer parameter connection')
    if output:
        require(editor.remove_graph_output_parameter(old), 'Cannot remove misspelled output')
    else:
        require(editor.remove_graph_input_parameter(old), 'Cannot remove misspelled input')
    require(BEL.compile_blueprint(bp), 'Cannot compile corrected parameter: ' + new)
    refresh_function_calls(bp, graph)
    return True

def main():
    owner = unreal.load_asset(BASE + '/Gameplay/Base/B_BaseCatastrophe')
    gm = unreal.load_asset(BASE + '/Base/B_ArmaGameMode')
    blueprints = [unreal.load_asset(p) for p in EAL.list_assets(BASE, recursive=True, include_folder=False) if isinstance(unreal.load_asset(p), unreal.Blueprint)]
    old, new = 'NedeedDefecnses', 'NeededDefences'
    replacements = {old: new, 'CraftDefwnce': 'CraftDefence', 'CalculateDamageFromCatastrope': 'CalculateDamageFromCatastrophe', '-CurrentRsourceCount': '-CurrentResourceCount', '-NewResouceCount': '-NewResourceCount', 'NewResoureCount': 'NewResourceCount', 'CatastroheDataAsset': 'CatastropheDataAsset'}
    before = {bp.get_path_name(): snapshot(bp, replacements) for bp in blueprints}
    changed = []
    if old in BEL.list_member_variable_names(owner, False):
        old_type = BEL.get_member_variable_type(owner, old)
        saved = []
        for path in EAL.list_assets(BASE + '/Gameplay/Catastrophes', recursive=True, include_folder=False):
            asset = unreal.load_asset(path)
            if asset.get_class() == owner.generated_class():
                saved.append((asset, dict(asset.get_editor_property(old))))
        require(new not in BEL.list_member_variable_names(owner, False), 'Target member already exists')
        require(BEL.add_member_variable(owner, new, old_type), 'Cannot create corrected member')
        BEL.set_blueprint_variable_category(owner, new, BEL.get_blueprint_variable_category(owner, old))
        require(BEL.compile_blueprint(owner), 'Cannot compile corrected member')
        for bp in blueprints:
            for editor, node in list(nodes(bp)):
                matching = [p for p in BEL.list_all_pins(node) if str(p.get_pin_name()) == old]
                if not matching:
                    continue
                require(node.get_class().get_name() == 'K2Node_VariableGet', 'Unexpected variable reference node')
                replacement = editor.add_get_member_variable_node(new, owner.generated_class().get_path_name())
                require(replacement is not None, 'Cannot create corrected variable reference')
                move_connections(node, replacement, {old: new})
                editor.remove_nodes([node])
                if bp not in changed:
                    changed.append(bp)
        for asset, value in saved:
            asset.set_editor_property(new, value)
        owner_editor = unreal.BlueprintGraphEditor.get_graph_editor(BEL.find_event_graph(owner))
        require(owner_editor.remove_member_variable(old), 'Cannot remove misspelled member')
        require(BEL.compile_blueprint(owner), 'Corrected catastrophe class failed to compile')
        for asset, value in saved:
            require(dict(asset.get_editor_property(new)) == value, 'Defence data lost during spelling correction')
        changed.extend([owner] + [asset for asset, value in saved])
    for old_graph, new_graph in [('CraftDefwnce', 'CraftDefence'), ('CalculateDamageFromCatastrope', 'CalculateDamageFromCatastrophe')]:
        graph = BEL.find_graph(gm, old_graph)
        if graph:
            BEL.rename_graph(graph, new_graph)
            require(graph.get_name() == new_graph, 'Failed to rename graph: ' + old_graph)
            if gm not in changed:
                changed.append(gm)
    for graph in BEL.list_graphs(gm):
        editor = unreal.BlueprintGraphEditor.get_graph_editor(graph)
        for local_old, local_new in [('-CurrentRsourceCount', '-CurrentResourceCount'), ('-NewResouceCount', '-NewResourceCount')]:
            if rename_local(gm, editor, local_old, local_new) and gm not in changed:
                changed.append(gm)
    for graph_name, param_old, param_new, output in [('AddResource', 'NewResoureCount', 'NewResourceCount', True), ('CalculateDamageFromCatastrophe', 'CatastroheDataAsset', 'CatastropheDataAsset', False)]:
        if rename_parameter(gm, BEL.find_graph(gm, graph_name), param_old, param_new, output) and gm not in changed:
            changed.append(gm)
    for bp in blueprints:
        require(BEL.compile_blueprint(bp), 'Blueprint compilation failed: ' + bp.get_name())
        require(before[bp.get_path_name()] == snapshot(bp, replacements), 'Graph connections or values changed: ' + bp.get_name())
    for obj in changed:
        require(EAL.save_loaded_asset(obj, only_if_is_dirty=False), 'Cannot save ' + obj.get_name())
    old_path = BASE + '/Gameplay/Catastrophes/DA_Catastrofe_Ponos'
    new_path = BASE + '/Gameplay/Catastrophes/DA_Catastrophe_Ponos'
    if EAL.does_asset_exist(old_path) and not EAL.does_asset_exist(new_path):
        require(EAL.rename_asset(old_path, new_path), 'Sample asset typo rename failed')
    (ROOT / 'Saved/Codex/typo_result.json').write_text(json.dumps({'success': True, 'renames': replacements, 'asset_rename': [old_path, new_path], 'graph_connections_preserved': True}, indent=2), encoding='utf-8')
    unreal.log('CODEX_TYPOS_COMPLETE')

if __name__ == '__main__':
    main()
