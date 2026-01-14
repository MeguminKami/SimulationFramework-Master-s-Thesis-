import simpy
import random
from logic import *

def setup_simulation():
    env = create_env()

    # Create Operators
    operator1 = Operator(env, capacity=1, name="Operator 1", node_id=1)
    operator2 = Operator(env, capacity=1, name="Operator 2", node_id=2)

    # Create Source
    source = Source(env, name="Source", node_id=3, capacity=1)
    source.set_operator_id(operator1.id)

    # Create Machine
    machine = Machine(
        env,
        capacity=1,
        generated_quantity=1,
        name="Machine",
        node_id=4,
        mode="manual",
        inputs=1,
        outputs=1,
        loading=2,
        operator_time=3,
        error_rate=0.01,
        min_process_time=2,
        max_process_time=5
    )
    machine.set_operator_id(operator1.id)

    # Create Conveyor
    conveyor = Conveyor(
        env,
        capacity=1,
        loading=1,
        name="Conveyor",
        node_id=5,
        min_process_time=1,
        max_process_time=2,
        inputs=1,
        outputs=1
    )
    conveyor.set_operator_id(operator1.id)

    # Create Buffer
    buffer = Buffer(
        env,
        capacity=2,
        loading=0,
        name="Buffer",
        node_id=6,
        inputs=1,
        outputs=1
    )
    buffer.set_operator_id(operator2.id)

    # Create Target
    target = Target(
        env,
        name="Target",
        node_id=7,
        loading=0
    )
    target.set_operator_id(operator2.id)

    # Connect nodes linearly
    source.add_outputs(machine)
    machine.add_outputs(conveyor)
    conveyor.add_outputs(buffer)
    buffer.add_outputs(target)

    machine.add_inputs(source)
    conveyor.add_inputs(machine)
    buffer.add_inputs(conveyor)
    target.add_inputs(buffer)

    # List of all nodes
    nodes = [source, machine, conveyor, buffer, target, operator1, operator2]
    validation_results = validate_closed_system(nodes)
    if validation_results['is_valid']:
        run_simulation(env, nodes, numPeriods=1, piecesPerPeriod=1)
    else:
        print("Erro de validação: ", validation_results['error'])

def main():
    print("Iniciando simulação...")
    setup_simulation()
    print("Simulação concluída!")

if __name__ == "__main__":
    main()