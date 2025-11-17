from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from playwright.async_api import Browser, Page, async_playwright

from .collector import ResponseCollector
from .types import CabinClass, RedemptionOption, RedemptionResult, SearchParams

SEARCH_URL = "https://www.singaporeair.com/en_UK/plan-travel/plan-book/flightsearch/?redeem=true"


async def _open_search_page(page: Page, credentials: Optional[Dict[str, str]]) -> None:
    await page.goto(SEARCH_URL, wait_until="networkidle")

    if not credentials:
        return

    try:
        await page.get_by_role("button", name=re.compile("log|sign", re.IGNORECASE)).click()
        await page.get_by_label("Email", exact=False).fill(credentials["username"])
        await page.get_by_label("Password", exact=False).fill(credentials["password"])
        await page.get_by_role("button", name=re.compile("log", re.IGNORECASE)).click()
        await page.wait_for_timeout(2000)
        await page.goto(SEARCH_URL, wait_until="networkidle")
    except Exception:
        # If the login overlay cannot be found we proceed unauthenticated.
        pass


async def _fill_search_form(page: Page, params: SearchParams) -> None:
    # Many of the inputs have accessible names; we use them so that minor DOM
    # changes do not immediately break the crawler.
    await page.get_by_text("Redeem flights", exact=False).click()
    await page.get_by_label("From", exact=False).fill(params.origin)
    await page.get_by_label("From", exact=False).press("Enter")
    await page.get_by_label("To", exact=False).fill(params.destination)
    await page.get_by_label("To", exact=False).press("Enter")

    if params.one_way:
        await page.get_by_label("One way", exact=False).check()
    else:
        await page.get_by_label("Return", exact=False).check()

    # Dates on the Singapore Airlines site are text inputs; we fall back to
    # typing the ISO date to trigger the date picker.
    await page.get_by_label("Departing", exact=False).fill(params.depart_date.isoformat())
    if not params.one_way and params.return_date:
        await page.get_by_label("Returning", exact=False).fill(params.return_date.isoformat())

    # Cabin selector is a drop-down with visible labels.
    await page.get_by_label("Cabin class", exact=False).click()
    await page.get_by_role("option", name=params.cabin.replace("_", " ").title()).click()

    await page.get_by_role("button", name="Search", exact=False).click()


async def _parse_payload(payload: Dict[str, Any]) -> List[RedemptionOption]:
    candidates: List[RedemptionOption] = []

    def maybe_option(entry: Dict[str, Any]) -> Optional[RedemptionOption]:
        miles = entry.get("miles") or entry.get("redeemMiles") or entry.get("mileage")
        cabin = entry.get("cabin") or entry.get("cabinClass")
        flight_number = entry.get("flightNumber") or entry.get("flight")
        availability = entry.get("availability") or entry.get("status") or "unknown"
        cash = entry.get("cash") or entry.get("cashFare")
        currency = entry.get("currency")

        try:
            if miles is None or cabin is None or flight_number is None:
                return None
            return RedemptionOption(
                flight_number=str(flight_number),
                cabin=CabinClass(str(cabin).replace(" ", "_").upper()),
                miles=int(miles),
                cash_component=float(cash) if cash is not None else None,
                currency=str(currency) if currency is not None else None,
                availability=str(availability),
                raw=entry,
            )
        except Exception:
            return None

    # Walk the payload looking for dictionaries that smell like options.
    stack: List[Any] = [payload]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            option = maybe_option(node)
            if option:
                candidates.append(option)
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)

    return candidates


async def perform_search(
    params: SearchParams, credentials: Optional[Dict[str, str]] = None, headless: bool = True
) -> RedemptionResult:
    async with async_playwright() as p:
        browser: Browser = await p.chromium.launch(headless=headless)
        page: Page = await browser.new_page()
        collector = ResponseCollector(page, url_predicate=lambda url: "award" in url or "redeem" in url)

        async with collector:
            await _open_search_page(page, credentials)
            await _fill_search_form(page, params)
            payloads = await collector.wait_for_json()

        await browser.close()

    options: List[RedemptionOption] = []
    for payload in payloads:
        options.extend(await _parse_payload(payload))

    return RedemptionResult(params=params, options=options)
