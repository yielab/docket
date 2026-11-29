BATCH_SIZE = 10


def batches(rows: list) -> list[list]:
    return [rows[i : i + BATCH_SIZE] for i in range(0, len(rows), BATCH_SIZE)]
