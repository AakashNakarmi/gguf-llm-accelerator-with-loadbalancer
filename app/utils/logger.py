import colorlog
import logging

def setup_logger():
    handler = colorlog.StreamHandler()
    handler.setFormatter(colorlog.ColoredFormatter(
        '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        log_colors={
            'DEBUG': 'cyan',
            'WARNING': 'yellow',
            'ERROR': 'red',
            'CRITICAL': 'red,bg_white',
        }
    ))
    
    logger = colorlog.getLogger("slm-load-balancer")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    
    # Remove default handlers to avoid double logging
    logger.propagate = False
    
    return logger

# Create logger instance
logger = setup_logger()