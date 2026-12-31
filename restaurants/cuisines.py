"""One cuisine vocabulary for OpenStreetMap, Yelp and the website."""

from typing import NamedTuple


class Category(NamedTuple):
    name: str
    osm: str
    yelp: str


CATEGORIES = {
    "romaneasca": Category(
        "Românească", "regional,local,romanian,românesc,romanesc,traditional", ""
    ),
    "italiana": Category(
        "Italiană", "italian,pasta,italian_pizza", "Italian,Pasta Shops"
    ),
    "pizza": Category("Pizza", "pizza,italian_pizza", "Pizza"),
    "burgeri": Category("Burgeri", "burger", "Burgers"),
    "americana": Category(
        "Americană",
        "american,hot_dog,hotdog",
        "American (New),American (Traditional),Southern,Soul Food,Cajun/Creole,"
        "Hot Dogs",
    ),
    "gratar": Category(
        "Grătar și friptură",
        "grill,barbecue,steak_house,steak,steak&beaf,sausage",
        "Barbeque,Steakhouses,Smokehouse",
    ),
    "pui": Category("Pui", "chicken", "Chicken Wings,Chicken Shop"),
    "peste": Category(
        "Pește și fructe de mare", "fish,seafood,fish_and_chips", "Seafood,Fish & Chips"
    ),
    "chinezeasca": Category(
        "Chinezească", "chinese", "Chinese,Cantonese,Szechuan,Dim Sum,Hot Pot"
    ),
    "japoneza": Category(
        "Japoneză și sushi", "japanese,sushi,ramen", "Japanese,Sushi Bars,Ramen"
    ),
    "asiatica": Category(
        "Alte bucătării asiatice",
        "asian,vietnamese,korean,thai,noodle,beef_bowl",
        "Vietnamese,Korean,Thai,Asian Fusion,Pan Asian,Taiwanese,Filipino,Noodles",
    ),
    "indiana": Category("Indiană", "indian,nepalese", "Indian,Pakistani"),
    "turceasca": Category(
        "Turcească și kebab", "turkish,turceasca,kebab,shawarma", "Turkish,Kebab"
    ),
    "araba": Category(
        "Libaneză și arabă",
        "lebanese,arab,middle_eastern,falafel,syrian",
        "Lebanese,Middle Eastern,Falafel",
    ),
    "greceasca": Category("Grecească", "greek,gyros", "Greek"),
    "mediteraneana": Category("Mediteraneană", "mediterranean", "Mediterranean"),
    "mexicana": Category(
        "Mexicană și latino",
        "mexican,tex-mex,latin_american,argentinian,brazilian,peruvian",
        "Mexican,Tacos,Tex-Mex,New Mexican Cuisine,Latin American,Cuban,Brazilian,"
        "Peruvian",
    ),
    "franceza": Category("Franceză", "french,crepe", "French,Creperies"),
    "europeana": Category(
        "Europeană și internațională",
        "international,european,european_cuisine,belgian,balkan,german,swiss,georgian,spanish,austrian,"
        "hungarian,portuguese,serbian,russian,ukrainian",
        "Modern European,German,Spanish,British",
    ),
    "supe": Category("Ciorbe și supe", "soup", "Soup"),
    "mic-dejun": Category(
        "Mic dejun și brunch",
        "breakfast,brunch,bagel,pancake,savory_pancakes",
        "Breakfast & Brunch,Diners,Bagels,Waffles",
    ),
    "sandvisuri": Category(
        "Sandvișuri și salate",
        "sandwich,salad",
        "Sandwiches,Salad,Delis,Wraps,Cheesesteaks",
    ),
    "cafenea": Category(
        "Cafea și deserturi",
        "coffee_shop,coffee,cafe,tea,cake,dessert,ice_cream,pie,donut",
        "Cafes,Coffee & Tea,Desserts,Bakeries,Donuts,Ice Cream & Frozen Yogurt",
    ),
    "pub": Category(
        "Bistro și pub",
        "bistro,pub,gastropub,bar,brasserie,irish",
        "Gastropubs,Pubs,Irish",
    ),
}


def _lookup(source):
    slugs = {}
    for slug, category in CATEGORIES.items():
        for tag in filter(None, getattr(category, source).split(",")):
            slugs.setdefault(tag, set()).add(slug)
    return slugs


OSM_CUISINES = _lookup("osm")
YELP_CUISINES = _lookup("yelp")


def match_cuisines(tags, lookup):
    return frozenset().union(*(lookup.get(tag, ()) for tag in tags))
