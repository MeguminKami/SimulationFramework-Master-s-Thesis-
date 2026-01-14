def print_validation_results(validation_results):
    print("\n===== CLOSED SYSTEM VALIDATION =====")

    if validation_results['is_valid']:
        print("✅ VALID System: All nodes are correctly connected.")
    else:
        print("❌ INVALID System: There are connectivity issues.")
        if 'error' in validation_results:
            print(f"   Error: {validation_results['error']}")

    print("\n----- Valid Paths -----")
    if validation_results['valid_paths']:
        for i, path in enumerate(validation_results['valid_paths'], 1):
            path_str = " → ".join([str(node_id) for node_id in path])
            print(f"Path {i}: {path_str}")
    else:
        print("No valid paths found.")

    print("\n----- Orphan Nodes -----")
    if validation_results['orphaned_nodes']:
        for node_id in validation_results['orphaned_nodes']:
            print(f"Node: {node_id}")
    else:
        print("No orphan nodes found.")

    print("\n----- Dead Ends -----")
    if validation_results['dead_ends']:
        for node_id in validation_results['dead_ends']:
            print(f"Node: {node_id}")
    else:
        print("No dead ends found.")

    if 'source_connectivity' in validation_results:
        print("\n----- Source Connectivity -----")
        for source_id, is_connected in validation_results['source_connectivity'].items():
            status = "✅ Connected" if is_connected else "❌ Disconnected"
            print(f"Source {source_id}: {status}")

    print("\n=======================================")


def print_nodes_info(nodes):
    print("===== Lista de Nodes =====")
    for node in nodes:
        print(f"ID: {getattr(node, 'id', None)}")
        print(f"Nome: {getattr(node, 'properties', {}).get('name', None)}")
        print(f"Classe: {node.__class__.__name__}")
        print(f"Propriedades: {getattr(node, 'properties', {})}")
        print(f"Lógica: {getattr(node, 'logic', {})}")
        print("-------------------------")


def print_node_info(node):
    print("===== Node Info =====")
    print(f"ID: {getattr(node, 'id', None)}")
    print(f"Nome: {getattr(node, 'properties', {}).get('name', None)}")
    print(f"Classe: {node.__class__.__name__}")
    print(f"Propriedades: {getattr(node, 'properties', {})}")
    print(f"Lógica: {getattr(node, 'logic', {})}")
    print(f"Buffers: {getattr(node, 'buffers', {})}")
    print("---------------------")
