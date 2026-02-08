from requests import Response


class NoDataResponseException(Exception):
    pass

def guard_against_no_data_response(response: Response):
    if response.status_code == 204:
        raise NoDataResponseException