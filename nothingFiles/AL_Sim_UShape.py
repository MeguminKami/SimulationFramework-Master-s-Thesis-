import simpy
import random
import statistics

"""
Assembly Line Simulation - U-shaped Configuration with 6 Stations and 3 Operators

Overview:
-----------
- The assembly line is arranged in a U-form with a total of 6 stations.
- There are 3 different operators, each responsible for specific stations:
    • Operator "primeiro" handles quality control and works at Stations 1 and 6.
    • Operator "segundo" works at Stations 2 and 3.
    • Operator "terceiro" works at Stations 4 and 5.
- Each station has its own machine with an associated error chance.
- A piece is considered finalized only if it passes through all stations in sequence without any error detection.

Machines:
-----------
- Every machine operates with a fixed work period of 10 time units.
- Machines 1, 2, 5, and 6 require an operator to function.
- Machines 3 and 4 do not require an operator (thus, they have a priority in operation).
- In every station, the piece must be manually loaded from the buffer into the machine slot, which takes 2 time units.
- After processing, the piece must be unloaded onto the conveyor (if available), which takes 1 time unit.
- The total stall time is defined as the sum of all intervals during which a piece is not actively processed - ..
 .. including time spent on transportation (conveyors), waiting for available buffer space, or queued for machine operation.

Conveyors and Buffers:
-----------
- Each station is preceded by its own conveyor and buffer subsystem.
- The conveyor moves pieces autonomously, but it only operates if the corresponding buffer is not full.
- Each conveyor can hold only 1 piece at a time.
- The conveyor operates in three phases:
    1. Start Position.
    2. Moving Phase: The piece moves from phase 1 to phase 2 if the buffer is not full.
    3. End Position: The piece moves for 1 time unit, then is unloaded into the buffer.
- Each buffer is located right beside its machine and can hold up to 2 pieces.

Operator Constraints:
-----------
- At any given time, an operator can work in only one station.
- Operator "primeiro" is responsible for quality control (Stations 1 and 6).
- Operator "segundo" works in Stations 2 and 3.
- Operator "terceiro" works in Stations 4 and 5.

"""

# Simulation Parameters
NUM_PERIODS = 1  # Total simulation periods
PIECES_PER_PERIOD = 10  # Number of pieces processed per period

# Time Parameters
PROCESSING_TIME = 10  # Work period for each machine
LOADING_TIME = 2  # Time to manually load a piece from buffer into the machine slot
CONVEYOR_TIME = 1  # Time a piece remains on the conveyor (moving phase)
UNLOADING_TIME = 1  # Time to unload a piece from the machine to the next conveyor (or final removal)

# Error Chances
QC_ERROR_CHANCE = 0.01  # Error chance for Quality Control stations (Stations 1 & 6)
STANDARD_ERROR_CHANCE = 0.01  # Error chance for other stations

# Global Log Counter for unique process ids in log entries
LOG_COUNTER = 0

# Station Definitions (ordered from 1 to 6)
# Each station has an error chance and an assigned operator.
# Machines 1,2,5,6 require an operator during processing.
# Machines 3 and 4 are automatic during processing.
STATIONS = [
    {"station_name": "Station 1", "operator": "primeiro", "error_chance": QC_ERROR_CHANCE, "requires_operator": True},
    {"station_name": "Station 2", "operator": "segundo", "error_chance": STANDARD_ERROR_CHANCE,
     "requires_operator": True},
    {"station_name": "Station 3", "operator": "segundo", "error_chance": STANDARD_ERROR_CHANCE,
     "requires_operator": False},
    {"station_name": "Station 4", "operator": "terceiro", "error_chance": STANDARD_ERROR_CHANCE,
     "requires_operator": False},
    {"station_name": "Station 5", "operator": "terceiro", "error_chance": STANDARD_ERROR_CHANCE,
     "requires_operator": True},
    {"station_name": "Station 6", "operator": "primeiro", "error_chance": QC_ERROR_CHANCE, "requires_operator": True}
]


# ---------------- Helper Function: Process a Single Piece ----------------
def piece_process(env, name, operators, conveyors, buffers, station_resources, results, logger, period_num):
    global LOG_COUNTER  # Counts the number of LOGGING events
    start_time = 0  # Initiates the variable

    for i, station in enumerate(STATIONS):

        yield buffers[i].put(1)  # Waits the buffer to be available

        if i == 0:  # Station 1
            start_time = env.now  # Cycle start time

        # Conveyor and Buffer Logging
        req_time = env.now
        with conveyors[i].request() as conv_req:  # Requests conveyor

            yield conv_req  # Waits until the conveyor is available

            # Logs the conveyor entry
            current_cycle = env.now - start_time
            LOG_COUNTER += 1
            logger.write(
                f"{period_num} | {name} | {'Source' if i == 0 else f'Machine#{i}'} -> Conveyor #{i + 1} | {current_cycle:.2f} | {env.now:.2f}\n")
            logger.flush()

            # Simulates the conveyor moving for 1 time unit
            yield env.timeout(CONVEYOR_TIME)

            # Logs the buffer entry
            current_cycle = env.now - start_time
            LOG_COUNTER += 1
            logger.write(
                f"{period_num} | {name} | Conveyor #{i + 1} -> Buffer #{i + 1} | {current_cycle:.2f} | {env.now:.2f}\n")
            logger.flush()

        # Machines
        with station_resources[i].request() as stat_req:  # Requests machine access

            req_time = env.now
            yield stat_req  # Waits until the machine is available
            req_time = env.now
            yield buffers[i].get(1)  # Take a piece from the buffer (blocking if empty)

            # Loading from buffer into machine
            with operators[station["operator"]].request() as op_req:  # Request the operator
                req_time = env.now
                yield op_req  # Waits until the operator is available

                # Logs a piece being removed from the buffer
                current_cycle = env.now - start_time
                LOG_COUNTER += 1
                logger.write(
                    f"{period_num} | {name} | Buffer #{i + 1} -> {station['operator']} | {current_cycle:.2f} | {env.now:.2f}\n")
                logger.flush()

                req_time = env.now
                yield env.timeout(LOADING_TIME)  # Simulates loading time

                # Logs a piece being loaded into a machine
                current_cycle = env.now - start_time
                LOG_COUNTER += 1
                logger.write(
                    f"{period_num} | {name} | {station['operator']} -> {station['station_name']} | {current_cycle:.2f} | {env.now:.2f}\n")
                logger.flush()

                # For stations requiring an operator during processing
                if station["requires_operator"]:
                    # Log start of processing
                    current_cycle = env.now - start_time
                    LOG_COUNTER += 1
                    logger.write(
                        f"{period_num} | {name} | Start Processing at {station['station_name']} | {current_cycle:.2f} | {env.now:.2f}\n")
                    logger.flush()

                    # Processing time is fixed (10 time units)
                    yield env.timeout(PROCESSING_TIME)

            # For stations NOT requiring an operator during processing
            if not station["requires_operator"]:
                # Log start of processing
                current_cycle = env.now - start_time
                LOG_COUNTER += 1
                logger.write(
                    f"{period_num} | {name} | Start Processing at {station['station_name']} | {current_cycle:.2f} | {env.now:.2f}\n")
                logger.flush()

                # Automatic machine: no operator request, just process
                yield env.timeout(PROCESSING_TIME)

            # Log end of processing
            current_cycle = env.now - start_time
            LOG_COUNTER += 1
            logger.write(
                f"{period_num} | {name} | End Processing at {station['station_name']} | {current_cycle:.2f} | {env.now:.2f}\n")
            logger.flush()

            # Error Check
            if random.random() < station["error_chance"]:
                # Error detected: simulate rejection removal
                with operators[station["operator"]].request() as op_req:  # Request operator
                    req_time = env.now
                    yield op_req  # Waits until the operator is available
                    yield env.timeout(UNLOADING_TIME)

                    current_cycle = env.now - start_time
                    LOG_COUNTER += 1
                    logger.write(
                        f"{period_num} | {name} | Rejected at {station['station_name']} | {current_cycle:.2f} | {env.now:.2f}\n")
                    logger.flush()
                    return  # End process upon error

            # For a successful process, the operator unloads the piece from the machine.
            current_cycle = env.now - start_time
            if i == len(STATIONS) - 1:
                with operators[station["operator"]].request() as op_req:  # Request operator
                    req_time = env.now
                    yield op_req  # Waits until the operator is available
                    yield env.timeout(UNLOADING_TIME)

                # Final station: unloading after QC (Success)
                LOG_COUNTER += 1
                logger.write(
                    f"{period_num} | {name} | Piece Complete | {current_cycle:.2f} | {env.now:.2f}\n")
                logger.flush()
            else:
                with operators[station["operator"]].request() as op_req:  # Request operator
                    req_time = env.now
                    yield op_req  # Waits until the operator is available
                    yield env.timeout(UNLOADING_TIME)

            # Station resource is released here

    # End of all stations (if no error occurred)
    results['successes'] += 1
    results['cycle_times'].append(env.now - start_time)


# ---------------- Run a Single Period of Simulation ----------------
def run_period(period_num, logger):
    env = simpy.Environment()
    num_stations = len(STATIONS)

    # Create a conveyor for each station (capacity = 1)
    conveyors = [simpy.Resource(env, capacity=1) for _ in range(num_stations)]

    # Create a buffer for each station as a Container with capacity = 2 (initial value 0)
    buffers = [simpy.Container(env, capacity=2, init=0) for _ in range(num_stations)]

    # Create a station resource for each station (ensuring only 1 piece processed at a time)
    station_resources = [simpy.Resource(env, capacity=1) for _ in range(num_stations)]

    # Operator resources (each with capacity = 1)
    operators = {
        'primeiro': simpy.Resource(env, capacity=1),
        'segundo': simpy.Resource(env, capacity=1),
        'terceiro': simpy.Resource(env, capacity=1)
    }

    # Dictionary to collect results
    results = {
        'cycle_times': [],
        'stall_times': [],
        'errors': 0,
        'successes': 0
    }

    # Launch piece processes
    for i in range(PIECES_PER_PERIOD):
        env.process((env, f"Piece_{i}", operators, conveyors, buffers, station_resources, results, logger,
                                  period_num))

    env.run()

    # Calculate metrics
    min_cycle = min(results['cycle_times']) if results['cycle_times'] else None
    avg_cycle = statistics.mean(results['cycle_times']) if results['cycle_times'] else None
    max_cycle = max(results['cycle_times']) if results['cycle_times'] else None
    yield_rate = (results['successes'] / PIECES_PER_PERIOD) * 100.0

    return {
        'period': period_num,
        'min_cycle': min_cycle,
        'avg_cycle': avg_cycle,
        'max_cycle': max_cycle,
        'yield': yield_rate
    }


# ---------------- Run All Periods ----------------
def run_simulation():
    all_periods = []

    with open("log.txt", "w") as log:
        log.write("Process id | Piece id | Station id | Current Cycle Time | Current Stall Time\n")
        for p in range(1, NUM_PERIODS + 1):
            metrics = run_period(p, log)
            all_periods.append(metrics)
            print(
                f"Period {p}: Cycle Time (min/avg/max): {metrics['min_cycle']:.2f}/{metrics['avg_cycle']:.2f}/{metrics['max_cycle']:.2f} | "
                f"Yield: {metrics['yield']:.2f}"
            )


# Function to organize the log.txt file
def reformat_log():
    # Open the file and read all non-empty lines
    with open("log.txt", "r") as file:
        lines = [line.rstrip("\n") for line in file if line.strip()]

    # Split each line by '|' and remove extra spaces from each cell.
    rows = [[cell.strip() for cell in line.split("|")] for line in lines]

    # Assume all rows have the same number of columns (based on the header)
    num_columns = len(rows[0])

    # Compute the maximum width needed for each column
    col_widths = [0] * num_columns
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(cell))

    # Reformat each row: center the text in each column using the maximum width
    formatted_lines = []
    for row in rows:
        formatted_cells = [cell.center(col_widths[i]) for i, cell in enumerate(row)]
        formatted_line = "  |  ".join(formatted_cells)
        formatted_lines.append(formatted_line)

    # Write the formatted lines back to the file
    with open("log.txt", "w") as file:
        for line in formatted_lines:
            file.write(line + "\n")


if __name__ == '__main__':
    run_simulation()
    reformat_log()
