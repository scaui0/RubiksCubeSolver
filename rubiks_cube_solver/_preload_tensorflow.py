import os
from logging import getLogger


getLogger(__name__).info("Initializing tensorflow...")
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
# noinspection PyUnresolvedReferences
import tensorflow
