"""Playwright regression for filters, cart persistence, and the confirmed quantity-validation crash.

Run run(page, base_url) from an async Playwright runner. base_url must come from
REACT_APP_BACKEND_URL. The boundary check does not create a successful order.
"""

async def run(page, base_url):
    await page.set_viewport_size({'width':1920,'height':1080})
    try:
        await page.goto(base_url+'/menu')
        await page.get_by_test_id('menu-grid').wait_for()
        await page.get_by_test_id('menu-search-input').fill('Misal')
        assert 'Misal Pav' in await page.get_by_test_id('menu-grid').inner_text()
        await page.get_by_test_id('menu-search-input').fill('')
        await page.get_by_test_id('food-filter-non-veg').click(force=True)
        assert 'Varhadi Chicken' in await page.get_by_test_id('menu-grid').inner_text()
        await page.get_by_test_id('food-filter-all').click(force=True)
        await page.locator('[data-testid^="add-to-cart-"]').first.click(force=True)
        await page.get_by_test_id('header-cart-link').click(force=True)
        await page.get_by_test_id('cart-items').wait_for()
        await page.reload()
        await page.get_by_test_id('cart-items').wait_for()
        print('PASS filters and persisted cart')
        while int(await page.locator('[data-testid^="quantity-"]').first.inner_text())<21:
            await page.locator('[data-testid^="increase-"]').first.click(force=True)
        await page.get_by_test_id('checkout-button').click(force=True)
        await page.get_by_test_id('checkout-name-input').fill('TEST_quantity_limit')
        await page.get_by_test_id('checkout-mobile-input').fill('9000000144')
        await page.get_by_test_id('checkout-address-input').fill('TEST_42 Kitchen Street Karjat')
        async with page.expect_response(lambda r:'/api/orders' in r.url and r.request.method=='POST') as info:
            await page.get_by_test_id('place-order-button').click(force=True)
        assert (await info.value).status==422
        await page.wait_for_timeout(500)
        assert await page.get_by_test_id('checkout-form').count()==1, 'Checkout unmounted after rendering raw Pydantic error objects'
        print('PASS checkout validation remains usable')
    except Exception as exc:
        print('FAIL',str(exc))
        raise

async def tracking_validation(page, base_url):
    try:
        await page.goto(base_url+'/track')
        await page.get_by_test_id('track-order-number-input').fill('X')
        await page.get_by_test_id('track-mobile-input').fill('9000000143')
        async with page.expect_response(lambda r:'/api/orders/status' in r.url) as info:
            await page.get_by_test_id('track-submit-button').click(force=True)
        assert (await info.value).status==422
        await page.wait_for_timeout(500)
        assert await page.get_by_test_id('track-form').count()==1, 'Tracking unmounted after rendering raw Pydantic error objects'
        print('PASS tracking validation remains usable')
    except Exception as exc:
        print('FAIL',str(exc))
        raise