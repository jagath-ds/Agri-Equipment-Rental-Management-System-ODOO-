def find_changes(before, after):
    return {
        key: {"old": before[key], "new": after[key]}
        for key in before
        if before[key] != after[key]
    }
