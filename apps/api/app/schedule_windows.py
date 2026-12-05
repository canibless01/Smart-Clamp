"""Shared representation bounds for Monday-based weekly permission windows."""
from .db import DomainError

def validate_windows(value,allow_empty=True):
    if not isinstance(value,list) or len(value)>8 or not allow_empty and not value:
        raise DomainError('invalid_automation','Choose at most eight allowed-supply windows.')
    last=0
    for window in value:
        if not isinstance(window,dict) or set(window)!={'start','end'} or type(window['start']) is not int or type(window['end']) is not int or not 0<=window['start']<window['end']<=10080 or window['start']<last:
            raise DomainError('invalid_automation','Weekly windows must be sorted, non-overlapping and use Monday-based minutes.')
        last=window['end']
    return value
