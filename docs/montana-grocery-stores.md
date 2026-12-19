# Montana grocery stores: research list

Researched 2026-12-19 for possible statewide expansion: which stores exist,
and **how each one publishes its weekly ad**. Per the owner's decision,
expansion should rely on sources we control (email newsletters, ads stores
send us), not crawling.

**Status:** research only. Nothing was signed up for, no forms were submitted,
and no bot walls were bypassed. Entries marked *(unverified)* need a human
check, and chain store counts drift. Treat this as a starting list, not a
source of truth.

**How it was built:** AI research agents read public pages: chain store
locators, storelocators.com, USDA SNAP retailer lists (via feedam.org), local
news, chamber pages, and the Shelby Report. Blocked or unavailable:
smithsfoodanddrug.com and wincofoods.com (403), walmart.com (bot wall), and the
Montana WIC vendor PDF (HTTP 500). That PDF would be the best single
authoritative list if opened by hand in a browser:
https://dphhs.mt.gov/assets/ecfsd/WIC/Retailers/eWICInforForRetailers/WICVendorListSP.pdf

---

## The short version: where weekly ads actually come from

| Channel | Stores | Notes |
|---|---|---|
| **Email list, already tracked** | Rosauers, Yoke's, Super 1, CHEF'STORE, Good Food Store | Already in the pipeline for Missoula |
| **Email list you could join** | **Chains:** Rosauers (other cities, rosauers.com/signup/), Super 1 (super1foods.com/sm/pickup/rsid/600/preferences, Constant Contact), Natural Grocers (naturalgrocers.com/join), CHEF'STORE (chefstore.com promo signup). **Independents:** Burnt Fork Market (Stevensville), Real Food Market & Deli (Helena, Mailchimp `eepurl.com/cWbpHz`), Bozeman Community Food Co-op (FoodEnews, bozo.coop/foodenews), Lockwood IGA (Billings, lockwoodiga.com/email-sign-up), Castle Mountain Grocery (White Sulphur Springs), Rex's Market (Choteau), Midtown Market 2 (Harlowton), Roxy's Market and Hungry Moose (Big Sky) | Best targets for the "per-store email alias" plan |
| **Probably email + ad, needs a browser check** | Stokes Market (Havre, Conrad), Picchioni's IGA (Roundup, Forsyth), Madison Foods (Ennis) | All on the ShopHero storefront (JavaScript only), which normally has both |
| **Shared flyer, one parse covers many stores** | **URM Harvest Foods "Indexed Weekly"** (about 12 small-town MT stores; already pulled via Flipp for Pattee Creek); **INFRA natural-foods flyer** (Third Street Market, Real Food, possibly Mountain Valley Foods and Withey's); **Super 1** (one ID+MT circular); **Albertsons/Safeway** (one division ad) | Biggest wins per unit of AI cost |
| **Email only through a loyalty account** | Albertsons, Safeway, Smith's (Kroger) | Needs an account with personal details; skip, or owner decides |
| **Web/PDF only** | Town & Country (regional web ads), **Reynolds Market** (5 eastern towns, one web ad), 2J's Fresh Market (Great Falls, monthly flyer), Target (digital), Whole Foods (sales page) | Would need fetching, not email; or ask the store to email it |
| **No weekly ad** | Walmart, Costco, Sam's Club, WinCo | Everyday pricing / member deals |
| **None found** | Almost every small independent | Facebook only, or nothing. Ask the store directly. |

---

## Signup plan: one signup per ad, not per store

Many stores share a single ad, so you only need to subscribe (or fetch) once
per **ad**, not once per store. This is the list to hand Duet. Counts are
approximate.

### Already covered: no new signups

| Ad | Stores it covers | How we get it now |
|---|---|---|
| Albertsons division ad | 30 Albertsons | Flipp (light use, as today) |
| URM Harvest Foods "Indexed Weekly" | ~12: Bigfork, Lakeside, Ronan, Pattee Creek, Burnt Fork, Darby, Great Falls, Lolo, St. Ignatius, Troy, Eureka, Thompson Falls (+ Cut Bank?) | Flipp, same flyer already pulled for Pattee Creek |
| Super 1 Idaho + Montana circular | 8 Super 1 | Existing Constant Contact email |
| Yoke's | 2 (Missoula) | Existing email (one shared ad) |

**About 52 stores are already covered with zero new signups.** Expanding them
statewide is mostly config work: label which towns each ad covers. No new
sources.

### Sign up once, covers several stores

| Signup | Stores it covers | Notes |
|---|---|---|
| **Natural Grocers** (naturalgrocers.com/join) | 4 (Billings, Helena, Kalispell, Missoula) | Chain-wide flyer |
| **Bozeman Community Food Co-op** FoodEnews | 2 (West Main + Downtown) | |
| **Picchioni's IGA** (picchionisiga.com) | 2 (Roundup + Forsyth) | Needs a browser check for the signup |
| **Stokes Market** (stokesmarket.com) | ~5 (Havre, Conrad, Florence, Anaconda, Butte) | Needs a browser check; the ad may be per store |
| **Rosauers** (rosauers.com/signup/) | 5 | Ads are per store; check whether one signup can pick several stores, otherwise up to 4 more (Belgrade, Bozeman, Kalispell, Libby) |
| **CHEF'STORE** promo email | 3 | Specials are per store; one signup may be enough, check |
| **INFRA natural-foods flyer** (via Real Food's Mailchimp, or each store's link) | Real Food (Helena), Third Street Market (Whitefish), maybe Mountain Valley Foods + Withey's (Kalispell) | Comes in **regional editions** (e.g. "NW"), so plan one per region, not one per store |
| **Smith's** (Kroger division ad) | 4 | Needs a Kroger loyalty account, so the owner decides |
| **Safeway** | 9 | Probably the same Albertsons division ad. If so, it's already covered: **check before signing up** |

### Sign up once, one store each

Lockwood IGA (Billings), Burnt Fork Market (Stevensville: its own specials on
top of the Harvest ad), Castle Mountain Grocery (White Sulphur Springs), Rex's
Market (Choteau), Midtown Market 2 (Harlowton), Roxy's Market (Big Sky),
Hungry Moose (Big Sky), Madison Foods (Ennis, needs a browser check).

### Web ad, no email: fetch once, or ask the store to email it

| Ad | Stores it covers |
|---|---|
| **Reynolds Market** weekly ad | 5 (Glendive, Glasgow, Sidney, Miles City, Baker) |
| **Town & Country** regional ads | 9 stores across **5 regional editions** (Bozeman, Billings, Helena, Dillon, Lewistown) + an Organic ad |
| 2J's Fresh Market monthly flyer | 1 (Great Falls) |

### Not one-for-all, even though it looks like it

- **IGA:** the national ad is hosted separately for each store (`<store>.ideal.sale/<id>`), and each owner sets their own prices. Every IGA is a separate signup (most have no email at all).
- **Multi-location independents with no ad found:** Heavens Peak (Libby + Eureka), Tande Grocery (Scobey + Poplar), Bear Paw Meats (Havre + Chinook), Watson's Market (Troy + Eureka, already covered by the Harvest ad).

### Bottom line

| | Signups / fetches | Stores covered |
|---|---|---|
| Already covered | 0 | ~52 |
| Multi-store signups | ~7–12 (depends on the Rosauers/CHEF'STORE/INFRA checks) | ~25–30 |
| Single-store signups | ~8 | 8 |
| Web ads to fetch or request | ~8 (Reynolds 1, Town & Country ~6, 2J's 1) | ~15 |

That's **about 25–30 signups or fetches for roughly 100 stores**, instead of
one per store. The rest (Walmart, Costco, WinCo, Sam's Club: no weekly ad) and
most small independents (no ad online) aren't reachable this way.

---

## Chains and multi-store banners

### Albertsons: 30 stores
Weekly ad at albertsons.com/weeklyad (store-tied, same ad across the
division). Email only through an "for U" account. **Already ingested via Flipp.**
Source: local.albertsons.com/mt.html

| City | Address | Notes |
|---|---|---|
| Anaconda | 1300 E Park Ave | |
| Belgrade | 6999 Jackrabbit Ln | |
| Billings | 1212 Grand Ave | 13th & Grand |
| Billings | 2334 Central Ave | 24th & Central |
| Billings | 3137 Grand Ave | Grand & Rehberg |
| Billings | 511 Central Ave | 6th & Central |
| Billings | 5317 Grand Ave | Grand & 52nd |
| Billings | 611 N 27th St | |
| Billings | 670 Main St | Heights |
| Bozeman | 200 S 23rd Ave | |
| Cut Bank | 501 W Main St | |
| Glasgow | 54151 US Hwy 2 E | |
| Glendive | 307 N Harmon St | |
| Great Falls | 1414 3rd St NW | |
| Great Falls | 2250 10th Ave S | |
| Hamilton | 1313 N 1st St | |
| Harlem | 117 Main St S | |
| Helena | 3151 N Montana Ave | |
| Kalispell | 900 W Idaho St | |
| Laurel | 205 S 1st Ave | |
| Lewistown | 117 W Janeaux St | |
| Livingston | 2120 W Park St | |
| Malta | 30 S 3rd St E | |
| Miles City | 519 S Haynes Ave | |
| Missoula | 1003 E Broadway St | |
| Missoula | 2205 Oxford St | |
| Missoula | 2230 N Reserve St | |
| Missoula | 3800 Russell St | Russell & Higgins |
| Shelby | 130 5th Ave N | |
| Wolf Point | 415 Blaine St | |

### Safeway (Albertsons Cos.): 9 stores
safeway.com/weeklyad *(unverified)*, for U account for email, probably on Flipp *(unverified)*.
Sources: local.safeway.com/safeway/mt.html, storelocators.com

| City | Address |
|---|---|
| Bozeman | 1735 W Main St |
| Butte | 2500 Massachusetts Ave |
| Butte | 310 W Front St |
| Deer Lodge | 201 N Main St |
| Dillon | 570 N Montana St |
| Hamilton | 101 E Main St |
| Helena | 611 N Montana Ave |
| Polson | 146 South Shore Route |
| Whitefish | 6580 Hwy 93 S |

### Smith's (Kroger): 4 stores
Digital ad only (Kroger ended print circulars in 2023); email needs a Kroger
account; the site blocks bots. Source: storelocators.com, MT WIC list snippet.

| City | Address | Store # |
|---|---|---|
| Bozeman | 1400 N 19th Ave | 170 |
| Columbia Falls | 419 Nucleus Ave | 168 |
| Great Falls | 1601 Market Place Dr | 166 |
| Kalispell | 195 3rd Ave E N | 172 |

### Rosauers (URM): 5 stores
Per-store web ad at rosauers.com/weekly-ad, a monthly ad, and **email signup
at rosauers.com/signup/**. Missoula is already tracked. Source: rosauers.com/locations

| City | Address |
|---|---|
| Belgrade | 104 Bandana St |
| Bozeman | 3255 Technology Blvd |
| Kalispell | 2150 US Hwy 93 S |
| Libby | 703 W 9th St |
| Missoula | 2350 S Reserve St |

### Super 1 Foods (URM): 8 stores (+ Polson unverified)
One circular for Idaho and Montana; email via Constant Contact (already
received). Source: the store list on Super 1's own June 2025 circular.

| City | Address | Notes |
|---|---|---|
| Columbia Falls | 2100 9th St W | |
| Kalispell (Evergreen) | 1346 Hwy 2 E | |
| Kalispell (City Center) | 55 1st Ave E N | |
| Great Falls | 3160 10th Ave S | Former Van's IGA site |
| Hamilton | 1131 N 1st St | |
| Helena | 3120 Queen Anne St | |
| Stevensville | 39 Stevensville Cutoff Rd W | |
| Whitefish | 6475 US Hwy 93 S | |
| Polson | 50331 US Hwy 93 | Missing from the 2025 circular; closed or rebranded? *(unverified)* |

### Yoke's Fresh Market: 2 stores (Missoula only)
Email ad on Wednesdays, already tracked. The two stores are the former
Missoula Fresh Market locations.

| City | Address |
|---|---|
| Missoula | 800 W Broadway St |
| Missoula | 3801 S Reserve St |

### Town & Country Foods: 9 stores (Montana-based, employee-owned)
Web ad with regional editions (Dillon, Lewistown, Billings, Bozeman, Helena,
plus an Organic ad); **no email signup found**. The site seen was
tncfoods.netlify.app, which may not be the official domain *(unverified)*.
Sources: Shelby Report 2024, KTVH.

| City | Address | Notes |
|---|---|---|
| Bozeman (Ferguson) | 4585 Field St | Replaced the N 19th store |
| Bozeman (S 11th) | 1611 S 11th Ave | |
| Bozeman (East Main) | 200 Highland Blvd | *(unverified)* |
| Belgrade | | |
| Livingston | 1217 W Park St | *(unverified)*; a second Livingston store is possible |
| Dillon | | |
| Lewistown | | |
| Billings | | |
| Helena | 306 Euclid Ave | Former Van's Thriftway |

### Harvest Foods and URM-supplied independents: about 12 stores
All share the **URM Harvest "Indexed Weekly" ad on Flipp**, the same one
already pulled for Pattee Creek, so one ad covers all of them. They mostly
don't run their own email lists. Source: URM's Harvest Foods locator (state=MT).

| City | Address | Store |
|---|---|---|
| Bigfork | 8111 Hwy 35 | Bigfork Harvest Foods |
| Lakeside | 105 Stoner Loop | Blacktail Grocery |
| Ronan | 63802 US Hwy 93 | Ronan Harvest Foods |
| Missoula | 704 SW Higgins Ave | Pattee Creek Market (tracked) |
| Stevensville | 601 Main St | Burnt Fork Market (also has its own email, see below) |
| Darby | 801 N Main | People's Harvest Foods / Peoples Market |
| Great Falls | 2505 6th Ave N | Hometown Harvest Foods (former Van's IGA) |
| Lolo | Hwy 93 S, Lolo Shopping Center | Lolo Harvest Foods |
| St. Ignatius | 16 N Main St | Rod's Harvest Foods |
| Troy | 607 E Missoula Ave | Watson's Market (SNAP lists "Steins Troy Market" at the same address) |
| Eureka | 33 Kaylin Lane | Watson's Market |
| Thompson Falls | 5254 Hwy 200 E | Sanders County Harvest Food |
| Cut Bank | 601 W Main St #1 | Cut Bank Harvest Foods *(unverified)* |

### Stokes Market: about 5 stores (Idaho chain, Associated Food Stores)
Took over the Gary & Leo's IGA stores in 2025. Weekly ad channel unknown (the
site showed only "Preparing your store"). Sources: Shelby Report 2025, thefoodpartners.com.

| City | Address | Notes |
|---|---|---|
| Havre | 730 1st St | |
| Conrad | 600/601 S Main St | Sources disagree |
| Florence | 5537 US Hwy 93 N | Former Gary & Leo's IGA |
| Anaconda | 1525 W Park Ave | |
| Butte | | *(unverified)* |

### IGA independents: roughly 20–30 stores (stale list, all unverified)
iga.com's locator didn't load. This list (mystore411) is clearly out of date:
the Van's IGA stores became Town & Country, Harvest Foods and Super 1, and
Gary & Leo's became Stokes. IGA's national ad is hosted per store at
`<banner>.ideal.sale/<storeid>`; each owner decides on email or Facebook.

| City | Address | Store |
|---|---|---|
| Absarokee | 2 S Woodard | Milligan's IGA |
| Belgrade | 205 Madison Ave | Lee & Dad's IGA Plus |
| Big Timber | 110 W 3rd | Big T IGA |
| Billings | 1960 Old Hardin Rd | Lockwood IGA |
| Billings | 4220 State Ave | Southside/Stateside IGA |
| Billings | 1540 13th St W | Van's Evergreen IGA (likely stale) |
| Bozeman | 912 N 7th Ave | Van's IGA (likely stale) |
| Broadus | 120 S Park | Broadus IGA |
| Browning | 1600 Main | Teeples IGA |
| Butte | 2005 Farragut Ave | East Gate IGA |
| Columbus | 133 N 5th | Columbus IGA Plus |
| Dillon | 201 S Idaho | Beaverhead IGA |
| Fairfield | 401 Central | Eagle IGA |
| Forsyth | 1026 Main St | Van's IGA (likely stale) |
| Great Falls | 701 1st Ave N | Everyday IGA |
| Hamilton | 600 S 1st St | Hamilton's IGA (SNAP: "Hamilton Market Inc.") |
| Hardin | 901 N Center Ave | Big Horn / Reese & Ray's IGA |
| Lame Deer | 501 Cheyenne Ave | Lame Deer Trading IGA |
| Laurel | 205 1st Ave S | Reese & Ray's IGA (same address as Albertsons, likely stale) |
| Lodge Grass | 100 Main St | Little Horn IGA |
| Red Lodge | 201 N Oakes Ave | Beartooth IGA |
| Roundup | 10 9th Ave W | Picchioni's IGA |
| Sheridan | 102 S Main | Walter's IGA |
| Sidney | 203 2nd Ave NW | Reese & Ray's / Valley View IGA |
| Whitehall | 2 W Hwy 2 | Jefferson IGA |

### Big box, warehouse and national chains

| Chain | MT stores | Weekly ad | Locations |
|---|---|---|---|
| **Walmart** | 14 | None (everyday pricing) | Billings (2525 King Ave W; 1649 Main St), Bozeman (1500 N 7th Ave), Butte (3901 Harrison Ave), Great Falls (701 Smelter Ave NE; 5320 10th Ave S), Havre (3510 US Hwy 2 W), Helena (2750 Prospect Ave), Kalispell (170 Hutton Ranch Rd), Laurel (101 Bernhardt Rd), Miles City (3205 Stower St), Missoula (4000 US-93 Bus; 3555 Mullan Rd), Polson (36318 Memory Ln) |
| **Costco** | 5 | Monthly member savings book (parked) | Billings (3880 Zoo Dr), Bozeman (2505 Catron St), Helena (2195 E Custer Ave), Kalispell (345 Cascade Loop, new), Missoula (3220 N Reserve St) |
| **Sam's Club** | 2 | Monthly Instant Savings | Billings (4420 King Ave E), Great Falls (401 Northwest Bypass) |
| **Target** | 7 | Digital, per store; light on grocery | Billings (403 Main St; 2601 Central Ave), Bozeman (2550 Catron St), Great Falls (2000 10th Ave S), Helena (3303 N Montana Ave), Kalispell (2365 US Hwy 93 N), Missoula (2420 N Reserve St) |
| **Natural Grocers** | 4 | Chain-wide "Health Hotline" flyer; email via naturalgrocers.com/join | Billings (304 S 24th St W), Helena (3061 N Montana Ave), Kalispell (2395 US Hwy 93 N), Missoula (2530 S 3rd St W) |
| **WinCo** | 4 (+ Great Falls unverified) | None (no-circular policy, unverified) | Billings (2424 Central Ave), Helena (2995 N Sanders St), Missoula (S Reserve St), Bozeman (2913 Max Ave) |
| **Whole Foods** | 1 | Web sales page per store | Bozeman (2905 W Main St); Missoula planned at 3333 Brooks St, around 2028 *(unverified)* |
| **CHEF'STORE** | 3 | chefstore.com/specials per store; promo email | Missoula (2501 Brooks St, tracked), Kalispell (1031 E Hwy 2, unverified), Helena (2885 N Sanders St) |
| Trader Joe's, Aldi, Grocery Outlet, Cash & Carry, Bi-Lo | 0 | — | Not in Montana |

---

## Independents: western Montana

**Strongest candidates:**
- **Burnt Fork Market** (Stevensville): email signup, a weekly specials page, and a print ad in the Bitterroot Star.
- **Real Food Market & Deli** (Helena): Mailchimp list plus sales pages.
- **The INFRA natural-foods flyer**: one flyer shared by several natural-foods stores.

Almost no other independent publishes an ad online.

### Missoula area
| Name | City | Address | Type | Weekly ad | Website / notes |
|---|---|---|---|---|---|
| Good Food Store | Missoula | 1600 S 3rd St W | Natural foods (nonprofit) | Email (footer) + flyer page | Tracked |
| Orange Street Food Farm | Missoula | 701 S Orange St | Independent supermarket | Web /weekly-ads (ShopHero) | Tracked. Config mentions a Reserve St store that research couldn't confirm. |
| Pattee Creek Market | Missoula | 704 SW Higgins Ave | Independent (Harvest/URM) | Flipp | Tracked |
| Worden's Market & Deli | Missoula | 451 N Higgins Ave | Small grocery / deli / wine | None found | More deli than grocery |
| Grizzly Grocery | Missoula | 447 Hill St | Neighborhood grocery | None found | Status *(unverified)* |
| Dama Rose International Food Market | Missoula | 715 Kensington Ave Ste 11 | Halal / Middle Eastern | None found | |
| Missoula International Market | Missoula | 1900 S Russell St | Ethnic *(unverified)* | None found | SNAP list only |
| Farm-to-Market Pork | Missoula | 401 W Broadway | Butcher | None found | Since 1974 |
| Double K Ranch Deli | Missoula (Paxson St) + Darby | | Butcher / deli | Monthly butcher box, not a weekly ad | |
| Babak's Bakery and Deli Mart | Missoula | 134 W Broadway | Russian / Eastern European | None found | Status *(unverified)*, 2017 source |
| Lolo Locker | Lolo | 6220 Caras Ln | Meat locker *(unverified)* | None found | |

### Bitterroot
| Name | City | Address | Type | Weekly ad | Website / notes |
|---|---|---|---|---|---|
| **Burnt Fork Market** | Stevensville | 601 Main St | Independent grocery (organic/local) | **Email signup; burntforkmarket.com/weekly-specials; Bitterroot Star print ad** | Strong candidate |
| Heritage Market LLC | Stevensville | 4362 Eastside Hwy | *(unverified)* | None found | SNAP only |
| Hamilton Market Inc. | Hamilton | 600 S 1st St | Supermarket (likely the Hamilton IGA) | None found | |
| Rainbow's End Natural Foods | Hamilton | 910 N 1st St | Natural foods | None found | Possibly closed *(unverified)* |
| Bitterroot General Store | Hamilton | 114 N 1st St | General store *(unverified)* | None found | |
| Hamilton Packing | Hamilton | 692 US Hwy 93 N | Butcher | None found | |
| Stokes Florence | Florence | 5537 US Hwy 93 N | Regional chain | Unknown | See Stokes above |

### Flathead / Mission Valley
| Name | City | Address | Type | Weekly ad | Website / notes |
|---|---|---|---|---|---|
| Mountain Valley Foods | Kalispell | 25 Commons Way | Natural foods (since 1989) | None on site; maybe INFRA *(unverified)* | mountainvalleyfoods.com |
| Withey's Health Foods | Kalispell | 1231 S Main St | Natural foods (since 1958) | None found; maybe INFRA *(unverified)* | |
| Mabuhay Oriental Market | Kalispell | 1085 US Hwy 2 W | Asian / Filipino | None found | |
| Deli of Europe | Kalispell | 2173 US Hwy 2 E | European deli / market | None found | |
| Markus Foods | Whitefish | 9 Baker Ave | Independent supermarket | None found | Since 1986 |
| **Third Street Market** | Whitefish | 244 Spokane Ave #B | Natural foods | **INFRA "Third Street Deals" flyer** | thirdstreetmarket.com |
| Perfect Cuts | Columbia Falls | 1030 3rd Ave E | Butcher *(unverified)* | None found | |
| Max's Market | Bigfork | 125 Village Ln | Specialty / organic | None found | Likely closed *(unverified)* |
| Moody's Market / Polson Bay Grocery | Polson | 50389 / 50451 US Hwy 93 | Employee-owned grocery | None found | Which store is which *(unverified)* |
| Mission Mountain Natural Foods | Polson | 319 Main St | Natural foods | None found | Status *(unverified)* |
| M&S Meats; Montana Marbled Meats | Polson | 214 1st St E; 46878 US Hwy 93 | Butchers | None found | |
| Stutzman's Country Market | St. Ignatius | 61307 Watson Rd | Amish bulk / general | None found | |
| Hi-Line Co. Deli & General Store | Ronan | | General store | None found | *(unverified)* |

### Lincoln / Sanders / Mineral counties
| Name | City | Address | Type | Weekly ad | Notes |
|---|---|---|---|---|---|
| Libby Empire Foods | Libby | 1406 Minnesota Ave | Independent supermarket | None found | Bakery + meat dept |
| Heavens Peak Organic Market | Libby / Eureka | 313 California Ave / 355 US Hwy 93 N | Natural foods | None found | |
| Amish Farm to Market Store | Libby | 5725 Farm to Market Rd | Amish bulk / bakery | None found | |
| Montana Market | Eureka | 400 Dewey Ave | Independent supermarket | None found | |
| McGowan Commercial Co | Plains | 116 E Railroad St | Grocery / mercantile | None found | |
| Little Bitterroot Corner Grocery | Plains | 201 S Hubbard St | Small grocery | None found | |
| Clark Fork Custom Meats | Plains | 15 Mollys Ln | Butcher | None found | |
| Grocery Surplus | Thompson Falls | 5468 MT Hwy 200 | Discount / surplus | None found | |
| Bucks Grocery; Camas Organic Market | Hot Springs | 223 Main St; 300 Main St | Small grocery; natural foods | None found | SNAP only |
| Darlow's Quality Foods (ex-Castles Market) | Superior | 301/302 River St | Small-town grocery | None found | |
| Superior Meats | Superior | 4212 Mullan Rd E | Meat *(unverified)* | None found | |

### Butte / Anaconda / Deer Lodge / Philipsburg
| Name | City | Address | Type | Weekly ad | Notes |
|---|---|---|---|---|---|
| Dancing Rainbow Natural Grocery | Butte | 9 S Montana St | Natural foods | None found | |
| Front Street Market | Butte | 8 W Front St | Italian specialty / deli | None found | Building listed for sale; status unclear |
| Western Meat & Sausage Block; Excelsior Meats | Butte | 820 Dewey Blvd; 422 N Excelsior Ave | Butchers | None found | |
| Butte Food Co-op | Butte | — | Co-op, **not open yet** | — | About 900 members, no store as of 2025 |
| Valley Foods | Deer Lodge | 711 Main St | Small-town supermarket (IGA?) | None found | |
| Huffman Grocery | Philipsburg | 1130 Broadway St W | Small-town grocery | None found | |
| Philipsburg Food Share | Philipsburg | 140 S Sansome St | Small independent grocery | Facebook / Instagram only | |

### Helena / Townsend / Seeley Lake
| Name | City | Address | Type | Weekly ad | Notes |
|---|---|---|---|---|---|
| **Real Food Market & Deli** | Helena | 1096 Helena Ave | Natural foods (since 1975) | **Mailchimp `eepurl.com/cWbpHz`; /monthly-sales, /real-deals** | INFRA member. Strong candidate. |
| Bob's Valley Market | Helena | 7507 N Montana Ave | Independent supermarket | None found | |
| Tizer Meats | Helena | 2805 York Rd | Butcher | None found | |
| Bob's Thriftway | Townsend | 310 S Pine St | Small-town supermarket | None found | Possibly closed *(unverified)* |
| Cory's / Corey's Valley Market | Seeley Lake | 3002 Hwy 83 | Small-town grocery | None found | |

---

## Independents: central and eastern Montana

**Strongest candidates:**
- **Bozeman Co-op:** weekly FoodEnews email with the sales flyer.
- **Lockwood IGA:** email signup plus weekly ad.
- **Castle Mountain Grocery, Rex's Market, Midtown Market 2:** email plus a weekly ad page.
- **Reynolds Market:** five towns share one web ad.

"None found" means no channel turned up online. Most small-town stores likely
use Facebook or the local paper, and Facebook wasn't checked.

### Bozeman / Gallatin / Park / Madison
| Name | City | Address | Type | Weekly ad | Website / notes |
|---|---|---|---|---|---|
| **Community Food Co-op** (2 stores) | Bozeman | 908 W Main St; 44 E Main St | Co-op | **FoodEnews weekly email (bozo.coop/foodenews)**; bozo.coop/deals | bozo.coop |
| Joe's Parkway Market | Bozeman | 903 W College St | Specialty grocery | None found | Family-owned |
| El Mercadito | Bozeman | 7710 Shedhorn Dr | Latino market | None found | *(unverified)* |
| Blue Basket Markets | Bozeman | 1035 Reeves Rd | Small market | None found | *(unverified)* |
| L&F Market | Manhattan | 106 E Main St | Small-town grocery | None found | |
| Three Forks Market | Three Forks | 510 S MT Hwy 2 W | Small-town grocery | None found | |
| **Roxy's Market** | Big Sky | 20 Huntley Dr | Independent supermarket | **Email form**, no ad page | roxysmarket.com |
| **Hungry Moose Market & Deli** | Big Sky | 209 Aspen Leaf Dr (+ Mountain Village) | Market / deli | **Newsletter form**, no weekly ad | hungrymoose.com |
| Country Market of Big Sky | Big Sky | 66 Market Place | Small grocery | None found | *(unverified)* |
| FoodWorks | Livingston | 412 E Park St | Natural foods | None found (info@foodworkslivingston.com) | foodworkslivingston.com |
| Madison Foods | Ennis | 4939 US Hwy 287 N | Small-town grocery | Probably via ShopHero site *(unverified)* | madisonfoods.com |
| Market Place | West Yellowstone | 22 Madison Ave | Small-town grocery | None found | |
| Food Roundup Supermarket | West Yellowstone | 107 N Dunraven St | Small-town grocery | None found | Since 1961; maybe seasonal |
| Ridley's Family Markets | Gardiner | 701 Scott St | **Regional chain** (ID/UT/WY) | None found | |

### Billings / Yellowstone / Carbon / Stillwater / Sweet Grass / Big Horn
| Name | City | Address | Type | Weekly ad | Website / notes |
|---|---|---|---|---|---|
| **Lockwood IGA** | Billings (Lockwood) | 1960 Old Hardin Rd | IGA, independent | **Email (lockwoodiga.com/email-sign-up)**; /weekly-ad; lockwoodiga.ideal.sale/30901 | Meskimen family since 1993 |
| Montana Harvest Natural Foods | Billings | 1710 Grand Ave | Natural foods | None found | Status *(unverified)* |
| Isabela Asian Market | Billings | 1005 24th St W | Filipino / Asian | None found | |
| Abarrote Asuncion | Billings | 1212 Grand Ave | Latino market | None found | *(unverified)*; same address as Albertsons 13th & Grand |
| Colima De Mis Amores | Billings | 2212 Grant Rd | Latino market | None found | *(unverified)* |
| Ranch House Meat Co | Billings | 2032 Old Hardin Rd | Butcher | None found | |
| Montana Prime Meats | Billings | 524 Liberty St | Butcher | None found | |
| 4th Avenue Meat Market | Billings | 117 N 25th St | Butcher | None found | |
| Meat Palace | Billings | 821 16th St W | Butcher | None found | *(unverified)* |
| Poly Food Basket | Billings | 2648 Poly Dr | Small grocery | None found | Status *(unverified)* |
| Chalet Market | Billings | 401 N 31st St | Specialty market | None found | 24th St W store closed ~2024 |
| Beartooth Market (Beartooth IGA) | Red Lodge | 201 N Oakes Ave | IGA, family-owned | None found | |
| Moon Lake Market | Red Lodge | 424 N Broadway | Small grocery | None found | *(unverified)* |
| Columbus IGA Plus | Columbus | 133 N 5th St | IGA, independent | None found | columbusiga.com is a parked domain |
| Emmett's Meats | Columbus | 637 N 9th St | Butcher | None found | |
| Stillwater Market | Absarokee | 2 S Woodard Ave | Small-town grocery | None found | Formerly Milligan's IGA |
| Joliet Country Market | Joliet | 205 S Main St | Small-town grocery | None found | |
| Valley Foods | Bridger | 105 N Main St | Small-town grocery | None found | |
| Big T IGA | Big Timber | 110 W 3rd Ave | IGA, independent | None found | |
| Uncommon Beef | Big Timber | 407 E 6th Ave | Butcher | None found | |
| Lynn's Superfoods | Hardin | 901 N Center Ave | Independent (WY group) | None found | Formerly Big Horn IGA |
| S Ranch Meats | Hardin | 930 3rd St W | Butcher | None found | |

### Great Falls / Rocky Mountain Front / Golden Triangle / Hi-Line
| Name | City | Address | Type | Weekly ad | Website / notes |
|---|---|---|---|---|---|
| 2J's Fresh Market | Great Falls | 105 Smelter Ave NE #17 | Natural foods + butcher | Monthly flyer page (2jsfreshmarket.com/monthly-flyers) | Rewards program |
| Big Sky Supermarket | Great Falls | 701 1st Ave N | Independent supermarket | None found | Replaced downtown Everyday IGA ~2024 |
| Central Avenue Meats | Great Falls | 422 Central Ave | Butcher | None found | |
| Discount Meats | Great Falls | 2020 2nd Ave N | Butcher | None found | |
| Thai Asia Market | Great Falls | 6214 2nd Ave N | Asian market | None found | 2014 source; may be closed |
| Belt Valley Grocery | Belt | 65 Castner St | Small-town grocery | None found | |
| River Market | Fort Benton | 1518 Front St | Small-town grocery | None found | |
| **Rex's Market** | Choteau | 29 1st St NE | Independent supermarket | **rexsmarket.com/weekly-ad + subscribe box** | |
| Mountain Front Market | Choteau | 501 N Main Ave | Natural foods | None found | *(unverified)* |
| Allen's Manix Store | Augusta | 10 Main St | Small-town grocery | None found | |
| Stokes Market | Conrad | 601 S Main St | Regional family grocer | Probably via ShopHero *(unverified)* | stokesmarket.com |
| Coulee Cuts | Conrad | 17 4th Ave SW | Butcher | None found | |
| Curry's Market | Valier | 628 Teton Ave | Small-town grocery | None found | |
| Christiaens Meats | Valier | 506 Montana Ave | Butcher | None found | |
| Oldtown Fresh Foods | Cut Bank | 601 W Main St | Small-town grocery | None found | Same address as "Cut Bank Harvest Foods" above |
| Teeples IGA | Browning | 209 Central Ave W | IGA, independent | None found | |
| Glacier Family Foods | Browning | 601 SE Boundary St | Small-town grocery | None found | |
| Chester Supermarket | Chester | 1498 US Hwy 2 | Small-town grocery | None found | |
| Stokes Market | Havre | 730 1st St | Regional family grocer | Probably via ShopHero *(unverified)* | Has a pharmacy |
| McLean's Grocery | Havre | 500 2nd St | Small grocery | None found | |
| Bear Paw Meats | Havre / Chinook | 1705 5th Ave / 760 9th St E | Butcher | None found | |
| Finley's Food Farm | Chinook | 400 Indiana Ave | Small-town grocery | None found | |
| Little River Trading Post | Harlem | 148 Assiniboine Ave | Small-town grocery | None found | |

No independent grocer found in Shelby or Malta.

### Central Montana
| Name | City | Address | Type | Weekly ad | Website / notes |
|---|---|---|---|---|---|
| Custom Cuts | Lewistown | 612 1st Ave S | Butcher | None found | |
| Big Sky Grocery | Near Moore | | Small grocery (Amish-run) | None found | No website |
| D's Supermarket | Stanford | 82 Central Ave | Small-town grocery | None found | |
| The Breaks General Store | Winnett | 110 E Main St | General store | None found | |
| **Midtown Market 2** | Harlowton | 207 3rd St NE | Small-town grocery | **midtownmarket2.com/weekly-ad + subscribe box** | |
| Super D Grocery | Ryegate | 203 Railway Ave E | Small-town grocery | None found | |
| **Castle Mountain Grocery** | White Sulphur Springs | 4273 US Hwy 12 E | Grocery + butcher + pharmacy | **Email subscribe; sale-ad page** | castlemountaingrocery.com |
| Mathis Food Farm | White Sulphur Springs | 106 E Main St | Small-town grocery | None found | |
| Picchioni's IGA | Roundup (+ Forsyth) | 10 9th Ave W | IGA, independent (100+ years) | Probably via ShopHero *(unverified)* | picchionisiga.com |
| Van Dyke's Supermarket | Roundup | 1215 Main St | Small-town grocery | None found | |

### Eastern Montana
| Name | City | Address | Type | Weekly ad | Website / notes |
|---|---|---|---|---|---|
| **Reynolds Market** | Glendive | 1014 W Bell St | Independent regional grocer (since 1925) | **Shared web weekly ad**, no email found | reynoldsmarket.com |
| Reynolds Market | Glasgow | 54218 US Hwy 2 | same | same | |
| Reynolds Market | Sidney | 404 N Central Ave | same | same | A warehouse store at 1151 S Central Ave also listed *(unverified)* |
| Reynolds Market | Miles City | 2106 Valley Dr E | same | same | *(unverified)* address |
| Reynolds Market | Baker | 216 Shopping Center Dr | same | same | |
| The Market | Sidney | 203 2nd Ave NW | Independent supermarket | None found | Formerly Reese & Ray's IGA |
| Big Sky Butcher | Glendive | 1401 N Merrill Ave | Butcher | None found | |
| Picchioni's IGA | Forsyth | 1026 Main St | IGA, independent | Same site as Roundup | Formerly Van's IGA |
| Rosebud Foods | Colstrip | 3 Cherry St | Small-town grocery | None found | |
| Lame Deer Trading Post | Lame Deer | 501 Cheyenne Ave | Small-town grocery | None found | Formerly an IGA |
| 3Bell Inc. (ex-Little Horn IGA) | Lodge Grass | 100 S Main St | Small-town grocery | None found | *(unverified)* |
| Broadus IGA | Broadus | 120 S Park | IGA, independent | None found | |
| Ekalaka Grocery | Ekalaka | 203 N Main St | Small-town grocery | None found | |
| Terry Super Valu | Terry | 104 Logan Ave | Small-town grocery | None found | |
| Circle Country Market | Circle | | Small-town grocery | None found | |
| Ryan Grocery | Jordan | 524 Main St | Small-town grocery | None found | |
| Rueb's Super Valu | Plentywood | 116 W 1st Ave | Small-town grocery | None found | |
| Tande Grocery | Scobey / Poplar | 118 Main St / 300 1st Ave | Small-town grocery | None found | |
| Main Street Grocery | Poplar | 217 2nd Ave W | Small-town grocery | None found | |
| The Grocery Stop | Culbertson | 111 Broadway Ave | Small-town grocery | None found | |
| Agland Co-op | Wolf Point | 300 US Hwy 2 / 603 US Hwy 2 W | Farm co-op store | None found | Probably fuel / convenience |

---

## Conflicts and things to check by hand

- **Orange Street Food Farm:** one source says 2 locations and our config mentions Reserve St, but western research found only 701 S Orange St.
- **Troy, 607 E Missoula Ave:** listed as both "Watson's Market" (URM) and "Steins Troy Market" (SNAP).
- **Laurel, 205 S 1st Ave:** *resolved*. The Reese & Ray's IGA closed in May 2022 and became the Albertsons.
- **Billings, 1212 Grand Ave:** SNAP lists Abarrote Asuncion at the Albertsons 13th & Grand address (maybe a suite next door).
- **Cut Bank, 601 W Main St:** "Cut Bank Harvest Foods" (URM list) vs "Oldtown Fresh Foods" (SNAP).
- **Stale IGA table above, now known:** Absarokee → Stillwater Market; Belgrade 205 Madison → Town & Country; Billings Van's Evergreen and Bozeman Van's → closed; Great Falls 701 1st Ave N → Big Sky Supermarket; Hardin → Lynn's Superfoods; Sidney → The Market; Lame Deer → Lame Deer Trading Post; Forsyth → Picchioni's IGA.
- **Super 1 Polson:** dropped from the 2025 circular.
- **Town & Country:** official domain, and Belgrade, Dillon, Lewistown and Billings addresses.
- **WinCo Great Falls:** reported as opening; status unknown.
- **Possibly closed:** Max's Market (Bigfork), Rainbow's End (Hamilton), Bob's Thriftway (Townsend), Babak's (Missoula), Grizzly Grocery (Missoula).
- **Gone:** Missoula Fresh Market (now Yoke's), the Van's IGA stores (now Town & Country / Harvest Foods / Super 1), Gary & Leo's IGA (now Stokes), Samar International Market (Missoula), Good Earth Market co-op (Billings, closed 2017).
- **Regional chain not yet listed above:** Ridley's Family Markets (Gardiner).
