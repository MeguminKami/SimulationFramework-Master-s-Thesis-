import simpy
import random
from statistics_func import *
from logger import *

TIME_FACTOR = 10  # Factor to scale time for simulation speed
COMPLETED = 1  # Constant to indicate a completed piece
REJECTED = -1  # Constant to indicate a rejected piece
KILL_PROCESS = -2  # Constant to indicate a process died


class Process(simpy.Resource):
    def __init__(self,
                 env,
                 capacity=1,
                 name='',
                 node_id=None,
                 mode='manual',
                 inputs=1,
                 outputs=1,
                 loading_time_mu=1,
                 loading_time_sigma=0,
                 process_time_mu=1,
                 process_time_sigma=0,
                 operator_time=0,
                 error_rate=0.0,
                 mtbf=0,
                 mttr=0,
                 mtbm=0,
                 tslm=0,
                 mtm=0,
                 process_yield=0):

        super().__init__(env, capacity=capacity)

        self.env = env

        self.id = node_id

        self.properties = {
            'name': name,
            'mode': mode.lower(),
            'inputs': inputs,
            'outputs': outputs,
            'error_rate': error_rate,
            'loading_time_mu': loading_time_mu,
            'loading_time_sigma': loading_time_sigma,
            'process_time_mu': process_time_mu,
            'process_time_sigma': process_time_sigma,
            'operator_time': operator_time,
            'mtbf': mtbf,
            'mttr': mttr,
            'mtbm': mtbm,
            'tslm': tslm,
            'mtm': mtm,
            'process_yield': process_yield,
        }

        self.logic = {
            'operator': None,
            'inputs': [],
            'outputs': [],
            'input_quantity': {},
            'output_quantity': {},
        }

        self.buffers = {
            'stock': 0,
            'inputsEvents': [],
            'outputsEvents': [],
            'input_quantity': {},
            'output_quantity': {},
            'process_start_time': None,
        }

    def set_operator_id(self, operator_id):
        self.logic['operator'] = operator_id

    def add_outputs(self, *outputs):
        # Check if all outputs are instances of simpy.Resource
        if not all(isinstance(o, VALID_CLASSES) for o in outputs):
            raise TypeError("All outputs must be instances of simpy.Resource.")

        # Append each outputs
        for o in outputs:
            self.logic['outputs'].append(o.id)

    def add_inputs(self, *inputs):
        # Check if all inputs are instances of simpy.Resource
        if not all(isinstance(i, VALID_CLASSES) for i in inputs):
            raise TypeError("All inputs must be instances of simpy.Resource.")

        # Append each inputs
        for i in inputs:
            self.logic['inputs'].append(i.id)

    def set_input_quantity(self, resource, quantity):

        # Check if all outputs are instances of simpy.Resource
        if not isinstance(resource, VALID_CLASSES):
            raise TypeError("The resource must be of type simpy.Resource or simpy.Container.")

        if resource.id not in self.logic['input_quantity']:
            self.logic['input_quantity'][resource.id] = 0

        self.logic['input_quantity'][resource.id] = 1 if quantity < 1 else quantity

    def get_input_quantity(self, unique_id):
        return self.logic['input_quantity'].get(unique_id, 1)

    def set_output_quantity(self, resource, quantity):
        # Check if all outputs are instances of simpy.Resource
        if not isinstance(resource, VALID_CLASSES):
            raise TypeError("The resource must be of type simpy.Resource or simpy.Container.")

        if resource.id not in self.logic['output_quantity']:
            self.logic['output_quantity'][resource.id] = 0

        self.logic['output_quantity'][resource.id] = 1 if quantity < 1 else quantity

    def get_output_quantity(self, unique_id):
        return self.logic['output_quantity'].get(unique_id, 1)

    def setInputNumber(self, inputs):
        self.properties['inputs'] = inputs
        self.logic['inputs'] = [None] * inputs

    def setOutputNumber(self, outputs):
        self.properties['outputs'] = outputs
        self.logic['outputs'] = [None] * outputs

    def addInputBuffer(self, piece_event, start_time):

        self.buffers['inputsEvents'].append(piece_event)

        # Updates buffing start time
        if self.buffers['process_start_time'] is None:
            self.buffers['process_start_time'] = start_time
        elif self.buffers['process_start_time'] > start_time:
            self.buffers['process_start_time'] = start_time
        elif self.buffers['process_start_time'] <= start_time:
            pass

        # To make it simple to simulate a multi-inputs Process working
        # we run the first inserted process when all inputs are inserted,
        # the other process just stays waiting forever
        # this is not the best way to do it, but it's the simplest
        if self.buffers['input_quantity'] == self.logic['input_quantity']:

            # Case of multiple inputs
            if len(self.buffers['inputsEvents']) > 1:
                flow = []
                for event in self.buffers['inputsEvents']:
                    flow.append(event.flow)
                    event.succeed()
                self.buffers['inputsEvents'].clear()
                return flow, True
            # Case of single input
            else:
                for event in self.buffers['inputsEvents']:
                    event.succeed()
                self.buffers['inputsEvents'].clear()
                return None, True

        return None, False

    def addOutputBuffer(self, piece_event):
        self.buffers['outputs'].append(piece_event)

    def clearInputBuffer(self):
        self.buffers['inputs'] = []

    def clearOutputBuffer(self):
        self.buffers['outputs'] = []


class Conveyor(simpy.Resource):

    def __init__(self, env,
                 capacity=1,
                 name='',
                 node_id=None,
                 loading_time_mu=1,
                 loading_time_sigma=0,
                 process_time_mu=1,
                 process_time_sigma=0,
                 inputs=1,
                 outputs=1):

        super().__init__(env, capacity=capacity)
        self.env = env

        self.id = node_id

        self.properties = {
            'inputs': inputs,
            'outputs': outputs,
            'name': name,
            'loading_time_mu': loading_time_mu,
            'loading_time_sigma': loading_time_sigma,
            'process_time_mu': process_time_mu,
            'process_time_sigma': process_time_sigma,
        }

        self.logic = {
            'operator': None,
            'inputs': [],
            'outputs': [],
        }

    def set_operator_id(self, operator_id):
        self.logic['operator'] = operator_id

    def set_capacity(self, new_capacity):
        self._capacity = new_capacity

    def add_outputs(self, *outputs):

        # Check if all outputs are instances of simpy.Resource
        if not all(isinstance(o, VALID_CLASSES) for o in outputs):
            raise TypeError("All outputs must be instances of simpy.Resource.")

        # Append each outputs
        for o in outputs:
            self.logic['outputs'].append(o.id)

    def add_inputs(self, *inputs):
        # Check if all inputs are instances of simpy.Resource
        if not all(isinstance(i, VALID_CLASSES) for i in inputs):
            raise TypeError("All inputs must be instances of simpy.Resource.")

        # Append each inputs
        for i in inputs:
            self.logic['inputs'].append(i.id)


class Buffer(simpy.Container):

    def __init__(self, env,
                 capacity=1,
                 name='',
                 node_id=None,
                 inputs=1,
                 outputs=1,
                 loading_time_mu=1,
                 loading_time_sigma=0):

        super().__init__(env, capacity=capacity)

        self.env = env

        self.id = node_id

        self.properties = {
            'inputs': inputs,
            'outputs': outputs,
            'loading_time_mu': loading_time_mu,
            'loading_time_sigma': loading_time_sigma,
            'name': name,
        }

        self.logic = {
            'operator': None,
            'inputs': [],
            'outputs': [],
        }

    def set_operator_id(self, operator_id):
        self.logic['operator'] = operator_id

    def add_outputs(self, *outputs):
        # Check if all outputs are instances of simpy.Resource
        if not all(isinstance(o, VALID_CLASSES) for o in outputs):
            raise TypeError("All outputs must be instances of simpy.Resource.")

        # Append each outputs
        for o in outputs:
            self.logic['outputs'].append(o.id)

    def add_inputs(self, *inputs):
        # Check if all inputs are instances of simpy.Resource
        if not all(isinstance(i, VALID_CLASSES) for i in inputs):
            raise TypeError("All inputs must be instances of simpy.Resource.")

        # Append each inputs
        for i in inputs:
            self.logic['inputs'].append(i.id)

    def is_full(self):
        return self.level >= self.capacity

    def is_empty(self):
        return self.level <= 0


class Source(simpy.Resource):
    def __init__(self, env,
                 name='Source',
                 node_id=None,
                 capacity=1, ):

        super().__init__(env, capacity=1)

        self.env = env

        self.id = node_id

        self.properties = {
            'name': name,
            'outputs': 1,
            'capacity': capacity,
        }

        self.logic = {
            'operator': None,
            'outputs': [],
        }

    def set_operator_id(self, operator_id):
        self.logic['operator'] = operator_id

    def add_outputs(self, *outputs):

        # Check if all outputs are instances of simpy.Resource
        if not all(isinstance(o, VALID_CLASSES) for o in outputs):
            raise TypeError("All outputs must be instances of simpy.Resource.")

        # Append each outputs
        for o in outputs:
            self.logic['outputs'].append(o.id)


class Target(simpy.Container):
    def __init__(self, env,
                 name='Target',
                 node_id=None,
                 loading_time_mu=1,
                 loading_time_sigma=0, ):

        super().__init__(env, capacity=1)

        self.env = env

        self.id = node_id

        self.properties = {
            'name': name,
            'inputs': 1,
            'loading_time_mu': loading_time_mu,
            'loading_time_sigma': loading_time_sigma,
        }

        self.logic = {
            'operator': None,
            'inputs': [],
        }

    def set_operator_id(self, operator_id):
        self.logic['operator'] = operator_id

    def add_inputs(self, *inputs):
        # Check if all inputs are instances of simpy.Resource
        if not all(isinstance(i, VALID_CLASSES) for i in inputs):
            raise TypeError("All inputs must be instances of simpy.Resource.")

        # Append each input
        for i in inputs:
            self.logic['inputs'].append(i.id)


class Operator(simpy.Resource):
    def __init__(self, env,
                 capacity=1,
                 name='',
                 node_id=None,
                 skill_level=1,
                 fatigue_factor=0.0,
                 hourly_cost=0):
        super().__init__(env, capacity=capacity)

        self.env = env

        self.id = node_id

        self.properties = {
            'connections': 0,
            'name': name,
            'skill_level': skill_level,
            'fatigue_factor': fatigue_factor,
            'hourly_cost': hourly_cost,
        }


class CustomEvent(simpy.events.Event):
    def __init__(self, env, flow=None):
        super().__init__(env)
        self.flow = flow


def create_env():
    return simpy.Environment()


def getNodeById(nodes, node_id):
    return next((node for node in nodes if node.id == node_id), None)


def scale_node_times(nodes, factor=10):
    for node in nodes:
        if 'operator_time' in node.properties:
            node.properties['operator_time'] *= factor
        if 'loading_time_mu' in node.properties:
            node.properties['loading_time_mu'] *= factor
        if 'loading_time_sigma' in node.properties:
            node.properties['loading_time_sigma'] *= factor
        if 'process_time_mu' in node.properties:
            node.properties['process_time_mu'] *= factor
        if 'process_time_sigma' in node.properties:
            node.properties['process_time_sigma'] *= factor
        if 'mtbf' in node.properties:
            node.properties['mtbf'] *= factor
        if 'mttr' in node.properties:
            node.properties['mttr'] *= factor
        if 'mtbm' in node.properties:
            node.properties['mtbm'] *= factor


def run_simulation(env, nodes, numPeriods=1, timePerPeriod=1, numPieces=5000):
    scale_node_times(nodes, TIME_FACTOR)

    PieceLogger = LoggerDB("Piece", ["ID", "NODE", "CYCLE_TIME", "PROCESS_TIME", "COMMENT"], TIME_FACTOR)
    OperatorLogger = LoggerDB("Operator", ["ID", "NAME", "NODE", "TYPE", "PROCESS_TIME", "PIECE"], TIME_FACTOR)
    sources = [node for node in nodes if isinstance(node, Source)]

    completed_counter = 0
    rejected_counter = 0
    completed_flow = []
    rejected_flow = []
    flows = []
    all_processes = []

    for period in range(1, numPeriods + 1):
        for src_num, source in enumerate(sources, start=1):
            for piece_num in range(1, numPieces + 1):
                piece_id = f"1.{src_num}.{piece_num}.1"
                flow = []
                result = env.process(piece_process(env, nodes, source.id, PieceLogger, OperatorLogger, piece_id, flow))
                all_processes.append((result, flow))

        env.run(until=period * timePerPeriod * TIME_FACTOR)

        # Creates the flow of pieces
        for process, flow in all_processes:
            if process.processed:
                return_value = process.value
                if return_value is not KILL_PROCESS:
                    if return_value is COMPLETED:
                        completed_counter += 1
                        flow.append(completed_counter)
                        completed_flow.append(flow)
                    elif return_value is REJECTED:
                        rejected_counter += 1
                        flow.append(rejected_counter)
                        rejected_flow.append(flow)

        all_processes.clear()

    flows.append(completed_flow)
    flows.append(rejected_flow)

    # Log the counters at the end
    PieceLogger.insert(
        "SUMMARY",
        "SYSTEM",
        env.now,
        env.now,
        f"Completed Pieces: {completed_counter}, Broken Pieces: {rejected_counter}"
    )

    return PieceLogger.export_log(), OperatorLogger.export_log(), flows


def piece_process(env, nodes, source, PieceLogger, OperatorLogger, piece, flow, last_node=None, start_time=None):
    # Flag for multiple yields
    multiple_yields = False

    # Gets source node information
    current_node = getNodeById(nodes, source)

    # SOURCE HANDLING ###################################
    if isinstance(current_node, Source):

        # Requests the source node
        current_node_req = current_node.request()
        yield current_node_req

        # Saves starting time
        if start_time is None:
            start_time = env.now

        # Saves operator information
        operator = getNodeById(nodes, current_node.logic['operator'])
        operator_yield = False
    ###########################################################

    # MULTIPLE YIELDS HANDLING ###################################
    if isinstance(current_node, Process):
        multiple_yields = True
    ###########################################################

    # Iterates over the nodes until the target is reached
    while not isinstance(current_node, Target):
        PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now, "In")

        # CURRENT NODE HANDLING ###################################
        if not multiple_yields:
            if isinstance(current_node, Process):

                # Creates an event for the Process input buffer
                ready = CustomEvent(env, piece)
                new_flow, last_input = current_node.addInputBuffer(ready, start_time)

                if not last_input:

                    # Release the current node
                    current_node.release(current_node_req)

                    # Release the operator
                    if operator_yield:
                        operator.release(operator_req)
                        operator_yield = False
                        OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                              "Release", env.now, piece)
                    yield ready
                    return KILL_PROCESS
                else:
                    yield ready

                    # Updates cycle time
                    start_time = current_node.buffers['process_start_time']
                    current_node.buffers['process_start_time'] = None

                    # If flow is not None, it means that the Process has multiple inputs
                    if new_flow is not None:
                        # Updates the flow with the new piece
                        flow.extend(new_flow)
                        # Updates the piece ID
                        parts = piece.split('.')
                        parts[0] = str(int(parts[0]) + 1)
                        piece = '.'.join(parts)

                # From here we assume we already have the total number of inputs
                # Simulates manual work
                if current_node.properties['mode'] == 'manual':

                    # Requests the operator to start the manual work
                    if not operator_yield:
                        operator_req = operator.request()
                        yield operator_req
                        operator_yield = True
                        OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                              "Request", env.now, piece)
                    else:
                        OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                              "Hold Manual", env.now, piece)

                    PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                       "Manual Work Start")

                    # Simulates the operation time
                    try:
                        yield env.timeout(get_process_time(current_node))
                    except:
                        print(f"Error in process time for piece {piece} at node {current_node.properties['name']}")

                    PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                       "Manual Work End")
                # Simulates the Process automatic work
                elif current_node.properties['mode'] == 'automatic':

                    # Release the operator
                    if operator_yield:
                        operator.release(operator_req)
                        operator_yield = False
                        OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                              "Release", env.now, piece)

                    PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                       "Automatic Work Start")

                    # Simulates the processing time
                    yield env.timeout(get_process_time(current_node))

                    PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                       "Automatic Work End")

                    # Requests operator
                    operator_req = operator.request()
                    yield operator_req
                    operator_yield = True
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Request", env.now, piece)
                # Simulates the Process work with and without the operator
                elif current_node.properties['mode'] == 'semi_automatic':

                    # Requests the operator to start the semi-automatic work
                    if not operator_yield:
                        operator_req = operator.request()
                        yield operator_req
                        operator_yield = True
                        OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                              "Request", env.now, piece)
                    else:
                        OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                              "Hold Semi", env.now, piece)

                    PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                       "Manual Work Start")

                    # Simulates operator task time
                    yield env.timeout(current_node.properties['operator_time'])

                    PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                       "Manual Work End")

                    # Release the operator
                    operator.release(operator_req)
                    operator_yield = False
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Release", env.now, piece)

                    PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                       "Automatic Work Start")

                    # Simulates the processing time
                    yield env.timeout(get_process_time(current_node))

                    PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                       "Automatic Work End")

                    # Requests operator
                    operator_req = operator.request()
                    yield operator_req
                    operator_yield = True
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Request", env.now, piece)



                # Reset the quantity in inputs
                for key in current_node.buffers['input_quantity']:
                    current_node.buffers['input_quantity'][key] = 0

                # Checks if the Process has an error rate
                if current_node.properties['error_rate'] > 0:
                    # Simulates a Process error
                    if random.random() < current_node.properties['error_rate'] / 100:

                        # Releases the operator
                        if operator_yield:
                            operator.release(operator_req)

                        # Releases the current node
                        current_node.release(current_node_req)

                        # Simulates a Process error
                        PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                           "Piece Rejected")

                        # Updates the flow
                        flow.append(piece)

                        return REJECTED

                # Here it's assume the Process already finished the process

                # Creates multiple process if the Process yield is bigger then 1
                if current_node.properties['process_yield'] >= 1:
                    for i in range(int(current_node.properties['process_yield'])):
                        parts = piece.split('.')
                        parts[-1] = str(i + 1)
                        new_piece = '.'.join(parts)
                        env.process(piece_process(env, nodes, current_node.id, PieceLogger, OperatorLogger, new_piece,
                                                  flow, current_node.id, start_time))

                    # Release the operator
                    if operator_yield:
                        operator.release(operator_req)
                        operator_yield = False
                        OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                              "Release", env.now, piece)

                    return KILL_PROCESS
            elif isinstance(current_node, Buffer):
                # Checks if the buffer has pieces
                while current_node.is_empty():
                    yield env.timeout(1)
            elif isinstance(current_node, Conveyor):
                # Releases the operator
                if operator_yield:
                    operator.release(operator_req)
                    operator_yield = False
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Release", env.now, piece)

                # Simulates the moving time
                PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                   "Automatic Work Start")

                if current_node.properties['process_time_mu'] > 0:
                    yield env.timeout(get_process_time(current_node))

                PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                   "Automatic Work End")
        else:
            multiple_yields = False  # Reset the flag for the next iteration
        ###########################################################

        # OUTPUT HANDLING #########################################
        if current_node.properties['outputs'] > 1:
            # For multiple outputs, try to find an available path
            output_requests = []

            # Create requests for all outputs
            for i in range(current_node.properties['outputs']):
                output_id = current_node.logic['outputs'][i]
                output_node = getNodeById(nodes, output_id)
                req = output_node.request()
                output_requests.append((output_node, req))

            # Wait for any request to succeed
            yield simpy.AnyOf(env, [req for _, req in output_requests])

            # Find the first successful request
            for node, req in output_requests:
                # Saves the node
                if req.triggered:
                    next_node = node
                    break

            # Cancel request after selecting the next node
            for node, req in output_requests:
                node.release(req)
        else:
            next_node = getNodeById(nodes, current_node.logic['outputs'][0])
        ###########################################################

        # BUFFER HANDLING ###################################
        if isinstance(current_node, Buffer):
            # Gets the operator to take the piece from the buffer
            operator = getNodeById(nodes, next_node.logic['operator'])

            # Requests the next operator
            operator_req = operator.request()
            yield operator_req
            operator_yield = True
            OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'], "Request",
                                  env.now, piece)
        ###########################################################

        # NEXT NODE HANDLING ###################################
        if isinstance(next_node, Process):
            # If the corresponding inputs is already full wait
            if next_node.get_input_quantity(current_node.id) == next_node.buffers['input_quantity'].get(current_node.id,
                                                                                                        -1):
                # Release the operator
                if operator_yield:
                    operator.release(operator_req)
                    operator_yield = False
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Release b/Full", env.now, piece)

                # Wait until the inputs is available
                while next_node.get_input_quantity(current_node.id) == next_node.buffers['input_quantity'].get(
                        current_node.id, -1):
                    yield env.timeout(1)

            # Inserts the inputs in the Process
            next_node.buffers['input_quantity'][current_node.id] = next_node.buffers['input_quantity'].get(
                current_node.id, 0) + 1

            # Requests the next node
            next_node_req = next_node.request()
            if not next_node_req.triggered:
                # Release the operator if node is not ready
                if operator_yield:
                    operator.release(operator_req)
                    operator_yield = False
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Release b/NotTriggered", env.now, piece)

            yield next_node_req


            # Checks for a special condition that if the current node is a Conveyor
            # and the next node is a automatic Process, the operator is not needed
            # these allow us to simulate a conveyor or a buffer that feeds an automatic Process
            if isinstance(current_node, Conveyor) and next_node.properties['mode'] == 'automatic':
                # Releases the operator
                if operator_yield:
                    operator.release(operator_req)
                    operator_yield = False
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Release Conveyor to Automatic", env.now, piece)

                # Simulates the moving time
                PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                   "Loading Start")
                if next_node.properties['loading_time_mu'] > 0:
                    yield env.timeout(get_loading_time(next_node))
                PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                   "Loading End")

                # Releases the current node
                if not isinstance(current_node, (Buffer, Target)):
                    current_node.release(current_node_req)

                # Passes the piece to the next node
                last_node = current_node
                current_node = next_node
                current_node_req = next_node_req

                # Gets the operator associated with the next node
                if last_node.logic['operator'] != current_node.logic['operator']:
                    operator = getNodeById(nodes, current_node.logic['operator'])

                PieceLogger.insert(piece, last_node.properties['name'], env.now - start_time, env.now, "Out")

                continue
            else:
                # Requests the operator to put the piece in the next node
                if not operator_yield:
                    operator_req = operator.request()
                    yield operator_req
                    operator_yield = True
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Request", env.now, piece)
                else:
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Hold in Process", env.now, piece)

            # Simulates the moving time
            PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                               "Loading Start")
            if next_node.properties['loading_time_mu'] > 0:
                yield env.timeout(get_loading_time(next_node))
            PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                               "Loading End")


            # Releases the current node
            if not isinstance(current_node, (Buffer, Target)):
                current_node.release(current_node_req)

            # Passes the piece to the next node
            last_node = current_node
            current_node = next_node
            current_node_req = next_node_req
        elif isinstance(next_node, Buffer):
            if isinstance(current_node, Conveyor):

                # CONVEYOR DONT REQUIRE AN OPERATOR REQUEST

                # Wait until the buffer is not full
                while next_node.is_full():
                    yield env.timeout(1)

                # Puts one piece in the buffer
                yield next_node.put(1)

                # Releases the current node
                if not isinstance(current_node, (Buffer, Target)):
                    current_node.release(current_node_req)

                PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now, "Out")

                # Passes the piece to the next node
                last_node = current_node
                current_node = next_node
                current_node_req = None  # No request needed for Buffer
            else:
                # Wait until the buffer is not full
                while next_node.is_full():
                    # Releases the operator
                    if operator_yield:
                        operator.release(operator_req)
                        operator_yield = False
                        OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                              "Release", env.now, piece)
                    yield env.timeout(1)

                # BUFFERS DONT REQUIRE A REQUEST

                # Requests the operator to put the piece in the next node
                if not operator_yield:
                    operator_req = operator.request()
                    yield operator_req
                    operator_yield = True
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Request", env.now, piece)
                else:
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Hold for Buffer", env.now, piece)

                yield next_node.put(1)  # Puts one piece in the buffer

                # Simulates the moving time
                PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                   "Loading Start")
                if next_node.properties['loading_time_mu'] > 0:
                    yield env.timeout(get_loading_time(next_node))
                PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                   "Loading End")


                # Releases the current node
                current_node.release(current_node_req)

                # Passes the piece to the next node
                last_node = current_node
                current_node = next_node
                current_node_req = None  # No request needed for Buffer

            PieceLogger.insert(piece, next_node.properties['name'], env.now - start_time, env.now,
                               f"Current:{next_node.level} Max:{next_node.capacity}")
        elif isinstance(next_node, Conveyor):

            # Requests the next node
            next_node_req = next_node.request()
            if not next_node_req.triggered:
                # Release the operator if node is not ready
                if operator_yield:
                    operator.release(operator_req)
                    operator_yield = False
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Realease Conveyor Full", env.now, piece)

            yield next_node_req

            # Checks for a special condition that if the current node is a Process
            # and the next node is a automatic Conveyor, the operator is not needed
            # these allow us to simulate a Process that feeds an automatic Conveyor

            if 'mode' in current_node.properties and current_node.properties['mode'] == 'automatic' and isinstance(next_node, Conveyor):
                pass
            else:
                # Requests the operator to put the piece in the next node
                if not operator_yield:
                    operator_req = operator.request()
                    yield operator_req
                    operator_yield = True
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Request", env.now, piece)
                else:
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Hold for Conveyor", env.now, piece)


                # Simulates the moving time
                PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                   "Loading Start")
                if next_node.properties['loading_time_mu'] > 0:
                    yield env.timeout(get_loading_time(next_node))
                PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                                   "Loading End")


            # Releases the current node
            if not isinstance(current_node, (Buffer, Target)):
                current_node.release(current_node_req)

            if operator_yield:
                operator.release(operator_req)
                operator_yield = False
                OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                      "Release", env.now, piece)

            # Passes the piece to the next node
            last_node = current_node
            current_node = next_node
            current_node_req = next_node_req
        elif isinstance(next_node, Target):

            # Request the operator to put the piece in the target
            if not operator_yield:
                operator_req = operator.request()
                yield operator_req
                operator_yield = True
                OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                      "Request", env.now, piece)
            else:
                OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                      "Hold", env.now, piece)

            # Simulates the moving time
            PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                               "Loading Start")
            if next_node.properties['loading_time_mu'] > 0:
                yield env.timeout(get_loading_time(next_node))
            PieceLogger.insert(piece, current_node.properties['name'], env.now - start_time, env.now,
                               "Loading End")


            # Releases the current node
            if not isinstance(current_node, (Buffer, Target)):
                current_node.release(current_node_req)

            # Releases the operator
            operator.release(operator_req)
            OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'], "Release",
                                  env.now, piece)

            PieceLogger.insert(piece, next_node.properties['name'], env.now - start_time, env.now,
                               "Piece Completed")

            # Updates the flow
            flow.append(piece)

            return COMPLETED
        ###########################################################

        # OPERATOR HANDLING ###################################
        if isinstance(current_node, Buffer):
            # Releases the current operator
            if operator_yield:
                operator.release(operator_req)
                operator_yield = False
                OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                      "Release", env.now, piece)
        elif isinstance(last_node, Buffer) and not isinstance(current_node, Buffer):
            operator = getNodeById(nodes, current_node.logic['operator'])
        elif isinstance(last_node, Buffer) and isinstance(current_node, Buffer):
            pass
        elif not isinstance(current_node, Conveyor):
            if last_node.logic['operator'] != current_node.logic['operator']:
                # Releases the current operator
                if operator_yield:
                    operator.release(operator_req)
                    operator_yield = False
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Release", env.now, piece)

                # Gets the next operator
                operator = getNodeById(nodes, current_node.logic['operator'])

                # Requests the next operator
                operator_req = operator.request()
                yield operator_req
                operator_yield = True
                OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                      "Request",
                                      env.now, piece)
            else:
                # Releases the current operator
                if operator_yield:
                    operator.release(operator_req)
                    operator_yield = False
                    OperatorLogger.insert(operator.id, operator.properties['name'], current_node.properties['name'],
                                          "Release", env.now, piece)
        ###########################################################

        # LAST NODE HANDLING ###################################
        if isinstance(last_node, Buffer):
            yield last_node.get(1)  # Gets one piece from the buffer
        ########################################################

        # INSIDE WHILE LOOP ######################
        PieceLogger.insert(piece, last_node.properties['name'], env.now - start_time, env.now, "Out")
        ###########################################################

    return KILL_PROCESS


def get_multiplicity(nodes, start_id):
    def traverse(node_id, visited=None):
        if visited is None:
            visited = set()

        if node_id in visited:
            return 0, None

        visited.add(node_id)
        current_node = getNodeById(nodes, node_id)

        if not isinstance(current_node, VALID_CLASSES):
            return 0, None

        if isinstance(current_node, Target):
            return 1, current_node

        if not current_node.logic['outputs']:
            return 0, None

        total_mult = 0
        final_node = None

        for output_id in current_node.logic['outputs']:
            next_node = getNodeById(nodes, output_id)

            quantity = 1
            if isinstance(next_node, Process) and current_node.id in next_node.logic['input_quantity']:
                quantity = next_node.get_input_quantity(current_node.id)

            sub_mult, sub_node = traverse(output_id, visited.copy())

            if sub_node is not None:
                total_mult += quantity * sub_mult
                final_node = sub_node

        return total_mult, final_node

    return traverse(start_id)


def validate_closed_system(nodes):
    errors = []

    # Step 1: Check if mandatory components are present
    sources = [node for node in nodes if isinstance(node, Source)]
    operators = [node for node in nodes if isinstance(node, Operator)]
    targets = [node for node in nodes if isinstance(node, Target)]

    if not sources:
        errors.append("No Source nodes found.")
    if not operators:
        errors.append("No Operator nodes found.")
    if not targets:
        errors.append("No Target nodes found.")

    # Step 2: Check if all the nodes have a valid operator connected
    operator_ids = {op.id for op in operators}
    for node in nodes:
        if not isinstance(node, (Operator, Buffer)):
            operator_id = node.logic.get('operator')
            if operator_id is None:
                errors.append(
                    f"Node '{node.properties.get('name', node.id)}' does not have an operator connected.")
            elif operator_id not in operator_ids:
                errors.append(
                    f"Node '{node.properties.get('name', node.id)}' references an invalid operator ID '{operator_id}'.")

    # Step 3: Check if the system is closed
    def dfs(node, visited):
        visited.add(node)
        for output_id in node.logic['outputs']:
            output = getNodeById(nodes, output_id)
            if isinstance(output, Target):
                return True  # Found a target, so this path is valid
            if output not in visited:
                if dfs(output, visited):
                    return True  # Continue traversing if not visited
        return False  # No target found along this path

    isclosed = True
    for source in sources:
        visited = set()
        if not dfs(source, visited) and isclosed:
            errors.append(f"The system is not closed!")
            isclosed = False

    # Step 4: Check for missing input/output connections
    for node in nodes:
        if isinstance(node, Source) and not node.logic['outputs']:
            errors.append(f"Source '{node.properties['name']}' missing output connection.")
        elif isinstance(node, Target) and not node.logic['inputs']:
            errors.append(f"Target '{node.properties['name']}' missing input connection.")
        elif isinstance(node, (Process, Conveyor, Buffer)):
            if len(node.logic['inputs']) != node.properties.get('inputs', 0):
                errors.append(
                    f"Node '{node.properties['name']}' has {len(node.logic['inputs'])} input connection(s), expected {node.properties.get('inputs', 0)}.")
            if len(node.logic['outputs']) != node.properties.get('outputs', 0):
                errors.append(
                    f"Node '{node.properties['name']}' has {len(node.logic['outputs'])} output connection(s), expected {node.properties.get('outputs', 0)}.")

    # Return validation result
    if errors:
        return {'is_valid': False, 'error': errors}
    else:
        return {'is_valid': True, 'error': []}  # Empty error list means no issues


def get_process_time(node):
    return int(sample_normal(node.properties['process_time_mu'], node.properties['process_time_sigma']))


def get_loading_time(node):
    return int(sample_normal(node.properties['loading_time_mu'], node.properties['loading_time_sigma']))


def simulate_cycle_time(nodes):

    sources = [node for node in nodes if isinstance(node, Source)]
    paths_times = []
    all_paths = []

    def get_node_total_time(node):

        total_time = 0

        if 'loading_time_mu' in node.properties and node.properties['loading_time_mu'] > 0:
            total_time += get_loading_time(node)

        if 'process_time_mu' in node.properties and node.properties['process_time_mu'] > 0:
            total_time += get_process_time(node)

        if 'operator_time' in node.properties:
            total_time += node.properties['operator_time']

        return total_time

    def traverse_path(current_node, visited_path, accumulated_time):

        current_path = visited_path + [current_node.id]
        current_time = accumulated_time + get_node_total_time(current_node)


        if isinstance(current_node, Target):
            paths_times.append(current_time)
            all_paths.append({
                'path': current_path,
                'time': current_time,
                'nodes': [node.properties.get('name', node.id) for node in
                          [getNodeById(nodes, node_id) for node_id in current_path]]
            })
            return
        else:
            for output_id in current_node.logic['outputs']:
                next_node = getNodeById(nodes, output_id)
                traverse_path(next_node, current_path, current_time)

    for source in sources:
        traverse_path(source, [], 0)

    if paths_times:
        medium_cycle_time = sum(paths_times) / len(paths_times)
    else:
        medium_cycle_time = 100  # Default value if no paths found

    print(all_paths)

    return medium_cycle_time


VALID_CLASSES = (Process, Conveyor, Buffer, Target, Source) # Valid classes for inputs and outputs
