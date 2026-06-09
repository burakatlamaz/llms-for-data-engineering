import argparse
import dataclasses
import functools
import hashlib
import json
import logging
import os
import pathlib
import threading
import time

import requests
import tqdm

from steps.helpers import get_requests_dir, get_responses_dir

logger = logging.getLogger(__name__)

USER = os.environ.get("AIDM_PROXY_USER")
URL = os.environ.get("AIDM_PROXY_URL", "http://localhost:8080")
CACHE_PATH = pathlib.Path(os.path.dirname(__file__)).joinpath("../data/openai_cache").resolve()


@dataclasses.dataclass
class Pair:
    request: dict
    response: dict | None = None
    thread: threading.Thread | None = None

    @functools.cached_property
    def cache_path(self) -> pathlib.Path:
        return CACHE_PATH / f"{hashlib.sha256(bytes(json.dumps(self.request), 'utf-8')).hexdigest()}.json"


if __name__ == '__main__':
    logging.basicConfig(format="[%(asctime)s][%(levelname)s] %(message)s", level=logging.INFO)

    parser = argparse.ArgumentParser(
        prog="execute_requests",
        description="Execute the API requests."
    )
    parser.add_argument(
        "exp_name",
        help="name of the experiment"
    )
    args = parser.parse_args()

    if not USER:
        raise SystemExit("Set AIDM_PROXY_USER before executing API requests.")

    # create cache directory
    CACHE_PATH.mkdir(parents=True, exist_ok=True)

    # check that API is reachable
    http_response = requests.post(
        url=URL + "/budget",
        json={"user": USER},
        headers={"Content-Type": "application/json"}
    )
    if http_response.status_code != 200:
        logger.error(f"request failed: {http_response} {http_response.content}")
        http_response.raise_for_status()

    # gather requests
    requests_dir = get_requests_dir(args.exp_name)
    responses_dir = get_responses_dir(args.exp_name, clear=True)

    reqs, req_names = [], []  # we need to remember these since sorting paths is not numerical
    for request_path in list(sorted(requests_dir.glob("*.json"))):
        with open(request_path, "r", encoding="utf-8") as file:
            request = json.load(file)
        request["user"] = USER
        request["seed"] = 248285
        reqs.append(request)
        req_names.append(request_path.name)

    # execute requests
    pairs = [Pair(req) for req in reqs]
    context = {"running": 0, "cached": 0, "failed": 0}
    with tqdm.tqdm(total=len(pairs), desc="execute requests") as progress_bar:
        for pair in pairs:
            # try to load response from cache
            if pair.cache_path.is_file():
                with open(pair.cache_path, "r", encoding="utf-8") as file:
                    cached_pair = json.load(file)
                if pair.request == cached_pair["request"]:
                    pair.response = cached_pair["response"]
                    context["cached"] += 1
                    progress_bar.update()

            # execute request
            if pair.response is None:
                while True:
                    if context["running"] < 5:  # mirrors restriction in API proxy
                        context["running"] += 1


                        def execute(p, pb, c):
                            http_response = requests.post(
                                url=URL + "/execute",
                                json=p.request,
                                headers={"Content-Type": "application/json"}
                            )
                            try:
                                p.response = http_response.json()
                            except requests.exceptions.JSONDecodeError:
                                p.response = {
                                    "error": {
                                        "status_code": http_response.status_code,
                                        "text": http_response.text,
                                    }
                                }

                            if http_response.status_code != 200:
                                logger.warning(f"request failed: {http_response} {http_response.content}")
                                c["failed"] += 1
                            else:
                                with open(p.cache_path, "w", encoding="utf-8") as cache_file:
                                    json.dump({"request": p.request, "response": p.response}, cache_file)
                            c["running"] -= 1
                            pb.update()


                        pair.thread = threading.Thread(target=execute, args=(pair, progress_bar, context))
                        pair.thread.start()
                        break
                    time.sleep(0.1)  # sleep between tries

        for pair in pairs:
            if pair.thread is not None:
                pair.thread.join()

    if context["cached"] > 0:
        logger.info(f"{context['cached']} responses were already cached")

    if context["failed"] > 0:
        logger.warning(f"{context['failed']} requests failed")

    # save responses
    responses = [pair.response for pair in pairs]
    for response, request_name in zip(responses, req_names):
        response_path = responses_dir / request_name
        with open(response_path, "w", encoding="utf-8") as file:
            json.dump(response, file)

    # display remaining monthly budget
    http_response = requests.post(
        url=URL + "/budget",
        json={"user": USER},
        headers={"Content-Type": "application/json"}
    )
    if http_response.status_code != 200:
        logger.error(f"request failed: {http_response} {http_response.content}")
        http_response.raise_for_status()
    logger.info(f"remaining monthly token budget: {int(http_response.json()['budget'] * 100)}%")
