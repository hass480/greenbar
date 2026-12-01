def average(nums):
    """Return the mean of nums. An empty list has an average of 0.0."""
    if not nums:
        return 0.0
    return sum(nums) / len(nums)


def spread(nums):
    """Return max - min, or 0 for an empty list."""
    if not nums:
        return 0
    return max(nums) - min(nums)
