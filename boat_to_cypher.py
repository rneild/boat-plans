import json

# Load your data
with open('data/boatdata.json', encoding='utf-8-sig') as f:
    boats = json.load(f)

cypher_lines = []


for boat in boats:
    first_built = boat.get('first_built')
    if not (isinstance(first_built, int) and first_built > 1980):
        continue
    # Create Boat node
    boat_props = {
        'post_id': boat['post_id'],
        'name': boat['post_title'].replace('"', '\\"'),
        'loa': boat.get('loa'),
        'beam': boat.get('beam'),
        'comfort_ratio': boat.get('comfort_ratio'),
        'bal_disp_ratio': boat.get('bal_disp_ratio'),
        'sa_disp_ratio': boat.get('sa_disp_ratio'),
        'disp_len_ratio': boat.get('disp_len_ratio'),
        'first_built': first_built,
        'last_built': boat.get('last_built'),
        'number_built': boat.get('number_built'),
        'hull_type': boat.get('hull_type'),
        'permalink': boat.get('permalink'),
    }
    props_str = ', '.join(f'{k}: {json.dumps(v)}' for k, v in boat_props.items() if v is not None)
    cypher_lines.append(f'CREATE (b{boat["post_id"]}:Boat {{{props_str}}});')

    # Builders
    for builder in boat.get('taxonomies', {}).get('builder', []):
        cypher_lines.append(f'MERGE (builder:Builder {{name: {json.dumps(builder)}}});')
        cypher_lines.append(f'MATCH (b:Boat {{post_id: {boat["post_id"]}}}), (builder:Builder {{name: {json.dumps(builder)}}}) MERGE (b)-[:BUILT_BY]->(builder);')

    # Designers
    for designer in boat.get('taxonomies', {}).get('designer', []):
        cypher_lines.append(f'MERGE (designer:Designer {{name: {json.dumps(designer)}}});')
        cypher_lines.append(f'MATCH (b:Boat {{post_id: {boat["post_id"]}}}), (designer:Designer {{name: {json.dumps(designer)}}}) MERGE (b)-[:DESIGNED_BY]->(designer);')

    # Rigs
    for rig in boat.get('taxonomies', {}).get('rig', []):
        cypher_lines.append(f'MERGE (rig:RigType {{name: {json.dumps(rig)}}});')
        cypher_lines.append(f'MATCH (b:Boat {{post_id: {boat["post_id"]}}}), (rig:RigType {{name: {json.dumps(rig)}}}) MERGE (b)-[:HAS_RIG]->(rig);')

    # Hulls
    for hull in boat.get('taxonomies', {}).get('hull', []):
        cypher_lines.append(f'MERGE (hull:HullType {{name: {json.dumps(hull)}}});')
        cypher_lines.append(f'MATCH (b:Boat {{post_id: {boat["post_id"]}}}), (hull:HullType {{name: {json.dumps(hull)}}}) MERGE (b)-[:HAS_HULL]->(hull);')

    # Keels
    for keel in boat.get('kell_type', []):
        cypher_lines.append(f'MERGE (keel:KeelType {{name: {json.dumps(keel)}}});')
        cypher_lines.append(f'MATCH (b:Boat {{post_id: {boat["post_id"]}}}), (keel:KeelType {{name: {json.dumps(keel)}}}) MERGE (b)-[:HAS_KEEL]->(keel);')

# Write to file
with open('boat_cypher_import.cypher', 'w', encoding='utf-8') as f:
    f.write('\n'.join(cypher_lines))

print("Cypher import script written to boat_cypher_import.cypher")
