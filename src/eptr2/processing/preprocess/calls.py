def process_special_calls(call_key, param_d):

    if call_key in ["bpm-orders", "bpm-orders-w-avg"]:
        if "date_time" in param_d.keys():
            raise Exception(
                f"date_time parameter is not supported for {call_key}. Use 'date' instead."
            )

    from eptr2.mapping.request import FIXED_PARAMS

    for name, value in FIXED_PARAMS.get(call_key, {}).items():
        param_d[name] = value

    return param_d
