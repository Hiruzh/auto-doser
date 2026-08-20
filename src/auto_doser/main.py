import logging
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


def main() -> None:
    logger.info("Auto Doser started")

    while True:
        time.sleep(60)


if __name__ == "__main__":
    main()