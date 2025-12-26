from __future__ import annotations

from pathlib import Path

from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.support.ui import WebDriverWait

from keyword_crawler.infra.driver_factory import DriverFactory
from keyword_crawler.infra.extractors import KeywordExtractor
from keyword_crawler.infra.selenium_actions import Actions
from keyword_crawler.repositories.csv_repository import CSVKeywordRepository
from keyword_crawler.services.category_service import CategoryService
from common.errors import FriendlyAIException, build_exception_metadata


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_PATH = PROJECT_ROOT / "keywords.csv"


def crawl_keywords(
    c1: str,
    c2: str | None = None,
    c3: str | None = None,
    *,
    output_path: Path | None = None,
    headless: bool = False,
    wait_timeout: int = 15,
    delay: float = 0.3,
    persist_csv: bool = True,
) -> list[str]:
    """
    Itemscout 카테고리 페이지에서 키워드를 추출해 리스트로 반환한다.

    Airflow 등에서 CSV 저장이 필요 없을 경우 `persist_csv=False`로 호출하면
    메모리 내 리스트만 사용 가능하다.
    """

    if not c1:
        raise FriendlyAIException(
            "KEYWORD_CRAWLER_INVALID_CATEGORY",
            "1차 카테고리가 비어 있어 키워드를 수집할 수 없습니다.",
            metadata={"category1": c1},
        )

    repository = None
    target_output = output_path or DEFAULT_OUTPUT_PATH
    if persist_csv:
        repository = CSVKeywordRepository(default_path=target_output)

    driver = None
    try:
        factory = DriverFactory(headless=headless)
        driver = factory.create()

        wait = WebDriverWait(driver, wait_timeout)
        actions = Actions(driver, wait)
        extractor = KeywordExtractor(driver, wait)
        service = CategoryService(
            driver,
            wait,
            actions,
            extractor,
            repository=repository,
            delay=delay,
        )
        categories = (c1, c2, c3)
        output_arg = repository.default_path if repository else None
        return service.crawl(categories, output_path=output_arg)
    except FriendlyAIException:
        raise
    except TimeoutException as exc:
        metadata = build_exception_metadata(
            exc,
            category1=c1,
            category2=c2,
            category3=c3,
            waitTimeout=wait_timeout,
        )
        raise FriendlyAIException(
            "KEYWORD_CRAWLER_TIMEOUT",
            "카테고리 페이지 응답이 지연되어 키워드를 수집하지 못했습니다. 잠시 후 다시 시도해주세요.",
            metadata=metadata,
        ) from exc
    except WebDriverException as exc:
        metadata = build_exception_metadata(
            exc,
            category1=c1,
            category2=c2,
            category3=c3,
            headless=headless,
        )
        raise FriendlyAIException(
            "KEYWORD_CRAWLER_BROWSER_ERROR",
            "키워드 크롤링 중 브라우저 제어에 실패했습니다. 브라우저 상태를 확인한 뒤 재시도해주세요.",
            metadata=metadata,
        ) from exc
    except Exception as exc:  # pragma: no cover - 안전망
        metadata = build_exception_metadata(
            exc,
            category1=c1,
            category2=c2,
            category3=c3,
        )
        raise FriendlyAIException(
            "KEYWORD_CRAWLER_UNKNOWN_ERROR",
            "키워드 크롤링 중 알 수 없는 오류가 발생했습니다.",
            metadata=metadata,
        ) from exc
    finally:
        if driver:
            driver.quit()
