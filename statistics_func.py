import numpy as np


def fit_normal(data):
    """
    Fit a normal distribution to data.
    Input:
        data: a single number or an iterable of numbers
    Returns:
        mu: mean of data
        sigma: standard deviation of data
    """
    arr = np.array(data, dtype=float)
    mu = arr.mean()
    sigma = arr.std(ddof=0)  # population standard deviation
    return mu, sigma


def sample_normal(mu, sigma):
    """
    Sample one value from a normal distribution.
    Input:
        mu: mean
        sigma: standard deviation
    Returns:
        A single random sample from N(mu, sigma^2)
    """
    return np.random.normal(mu, sigma)
