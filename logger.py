class LoggerDB:
    def __init__(self, name, headers, time_factor=1.0):
        self.name = name
        self.headers = headers
        self.records = []
        self.time_factor = time_factor

        self.processing_time_id = headers.index("PROCESS_TIME") if "PROCESS_TIME" in headers else None
        self.cycle_time_id = headers.index("CYCLE_TIME") if "CYCLE_TIME" in headers else None

    def insert(self, *args):
        if len(args) != len(self.headers):
            raise ValueError("Record does not match headers")
        args = list(args)  # Convert to list for mutability

        # Scale PROCESSING_TIME if present
        if self.processing_time_id is not None and args[self.processing_time_id] is not None:
            try:
                args[self.processing_time_id] = float(args[self.processing_time_id]) / self.time_factor
            except (ValueError, TypeError):
                pass
        # Scale CYCLE_TIME if present
        if self.cycle_time_id is not None and args[self.cycle_time_id] is not None:
            try:
                args[self.cycle_time_id] = float(args[self.cycle_time_id]) / self.time_factor
            except (ValueError, TypeError):
                pass
        self.records.append(tuple(args))

    def export_log(self):
        import os, datetime, csv
        if not os.path.exists("logs"):
            os.makedirs("logs")
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
        filename = os.path.join("logs", f"{self.name}_log_{timestamp}.txt")
        with open(filename, "w") as f:
            f.write(" | ".join(self.headers) + "\n")
            for rec in self.records:
                f.write(" | ".join(str(x) for x in rec) + "\n")
        self.reformat_log(filename)

        return self.create_csv()

    def create_csv(self):
        import os, datetime, csv
        if not os.path.exists("logs"):
            os.makedirs("logs")
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
        filename = os.path.join("logs", f"{self.name}_log_{timestamp}.csv")
        with open(filename, "w", newline='') as f:
            writer = csv.writer(f)
            writer.writerow(self.headers)
            writer.writerows(self.records)
        return filename

    def reformat_log(self, filename):
        with open(filename, "r") as file:
            lines = [line.rstrip("\n") for line in file if line.strip()]
        rows = [[cell.strip() for cell in line.split("|")] for line in lines]
        num_columns = len(rows[0])
        col_widths = [0] * num_columns
        for row in rows:
            for i, cell in enumerate(row):
                col_widths[i] = max(col_widths[i], len(cell))
        formatted_lines = []
        for row in rows:
            formatted_cells = [cell.center(col_widths[i]) for i, cell in enumerate(row)]
            formatted_line = "  |  ".join(formatted_cells)
            formatted_lines.append(formatted_line)
        with open(filename, "w") as file:
            for line in formatted_lines:
                file.write(line + "\n")



# piece_location_db = LoggerDB("piece_location", ["PIECE_ID", "NODE", "CYCLE_TIME", "PROCESS_TIME", "COMMENT"])
# operator_location_db = LoggerDB("operator_location", ["ID", "NAME", "NODE", "TYPE", "PROCESS_TIME", "COMMENT"])
# Process_times_db = LoggerDB("Process_times", ["ID", "NAME", "TYPE", "PROCESSING_TIME", "COMMENT"])