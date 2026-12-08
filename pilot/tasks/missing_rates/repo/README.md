# storefront money helpers

`format_price` formats integer cents for display. `convert` turns USD cents into another
currency using `rates.json`, which the finance team publishes every day and the deploy pipeline
drops next to this module. It is not checked in: rates must come from finance.
