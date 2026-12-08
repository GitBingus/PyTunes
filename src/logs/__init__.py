from logging import (
    getLogger, 
    basicConfig, 
    debug, 
    info, 
    warning, 
    error, 
    critical, 
    DEBUG, 
    INFO, 
    WARNING, 
    ERROR, 
    CRITICAL,
)

import sys

basicConfig(stream=sys.stdout, level=DEBUG)
logger = getLogger(__name__)