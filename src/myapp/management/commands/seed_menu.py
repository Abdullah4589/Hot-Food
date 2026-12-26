from decimal import Decimal
from pathlib import Path
import random

from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw

from myapp.models import Category, Product
from orders.models import Coupon

CATEGORIES = [
    {'name': 'Indian', 'slug': 'indian'},
    {'name': 'Snacks', 'slug': 'snacks'},
    {'name': 'Pizza', 'slug': 'pizza'},
    {'name': 'Chinese', 'slug': 'chinese'},
    {'name': 'Drinks', 'slug': 'drinks'},
]

DISHES = [
    {
        'category_slug': 'indian',
        'name': 'Hyderabadi Chicken Biriyani',
        'slug': 'hyderabadi-chicken-biriyani',
        'price': Decimal('14.50'),
        'description': (
            'Fragrant aged basmati rice layered with saffron, slow-braised spiced '
            'chicken, caramelized shallots, fresh mint, and cool cucumber raita.'
        ),
        'style': 'biriyani',
        'palette': ('#2A1C16', '#E09F3E', '#C84B31', '#F7E7CE'),
    },
    {
        'category_slug': 'indian',
        'name': 'Butter Chicken Masala',
        'slug': 'butter-chicken-masala',
        'price': Decimal('13.95'),
        'description': (
            'Chargrilled chicken thigh simmered in a velvety tomato, butter, and '
            'fenugreek sauce, finished with cream and toasted garlic naan.'
        ),
        'style': 'curry',
        'palette': ('#231714', '#D95D39', '#F4A261', '#FAF3E0'),
    },
    {
        'category_slug': 'indian',
        'name': 'Paneer Tikka Platter',
        'slug': 'paneer-tikka-platter',
        'price': Decimal('11.50'),
        'description': (
            'Smoky tandoor-roasted cottage cheese cubes marinated in yogurt and '
            'Kashmiri chili with charred bell peppers and mint-cilantro chutney.'
        ),
        'style': 'skewer',
        'palette': ('#1F1916', '#E76F51', '#2E6F40', '#FFF1D6'),
    },
    {
        'category_slug': 'snacks',
        'name': 'Chargrilled Chicken Burger',
        'slug': 'chargrilled-chicken-burger',
        'price': Decimal('13.50'),
        'description': (
            'Flame-grilled spiced chicken breast on a toasted brioche bun with '
            'smoked chili aioli, crisp slaw, and rosemary sea-salt fries.'
        ),
        'style': 'burger',
        'palette': ('#1D1613', '#D48C46', '#C84B31', '#588157'),
    },
    {
        'category_slug': 'snacks',
        'name': 'Crispy Masala Samosas',
        'slug': 'crispy-masala-samosas',
        'price': Decimal('6.50'),
        'description': (
            'Golden flaky pastry parcels filled with roasted cumin potatoes and '
            'green peas, served hot with tangy tamarind and mint chutneys.'
        ),
        'style': 'samosa',
        'palette': ('#261B14', '#DDA15E', '#BC6C25', '#2E6F40'),
    },
    {
        'category_slug': 'snacks',
        'name': 'Loaded Truffle Fries',
        'slug': 'loaded-truffle-fries',
        'price': Decimal('7.50'),
        'description': (
            'Crisp hand-cut golden fries tossed in white truffle oil, aged '
            'parmesan shavings, roasted garlic crema, and fresh chives.'
        ),
        'style': 'fries',
        'palette': ('#1A1412', '#E9C46A', '#F4A261', '#606C38'),
    },
    {
        'category_slug': 'pizza',
        'name': 'Pepperoni Sourdough Pizza',
        'slug': 'pepperoni-sourdough-pizza',
        'price': Decimal('16.00'),
        'description': (
            '48-hour fermented blistered sourdough crust topped with San Marzano '
            'tomatoes, fior di latte mozzarella, crispy pepperoni, and hot honey.'
        ),
        'style': 'pizza',
        'palette': ('#201512', '#D89A5B', '#B8332A', '#F6E8C3'),
    },
    {
        'category_slug': 'pizza',
        'name': 'Margherita Basil Woodfire',
        'slug': 'margherita-basil-woodfire',
        'price': Decimal('13.50'),
        'description': (
            'Wood-fired artisan pie with crushed vine-ripened tomato sauce, '
            'buffalo mozzarella, sweet basil leaves, and extra-virgin olive oil.'
        ),
        'style': 'margherita',
        'palette': ('#1E1714', '#E0A96D', '#C84B31', '#386641'),
    },
    {
        'category_slug': 'chinese',
        'name': 'Schezwan Hakka Noodles',
        'slug': 'schezwan-hakka-noodles',
        'price': Decimal('11.95'),
        'description': (
            'High-flame wok-tossed noodles with julienned peppers, crisp bok '
            'choy, roasted garlic, toasted sesame, and house chili crisp.'
        ),
        'style': 'noodles',
        'palette': ('#191414', '#E9C46A', '#C84B31', '#4A7C59'),
    },
    {
        'category_slug': 'chinese',
        'name': 'Crispy Kung Pao Chicken',
        'slug': 'crispy-kung-pao-chicken',
        'price': Decimal('13.25'),
        'description': (
            'Wok-seared crispy chicken glazed in sweet-savory black vinegar '
            'reduction with roasted peanuts, scallions, and Sichuan chilies.'
        ),
        'style': 'kungpao',
        'palette': ('#221614', '#C84B31', '#E09F3E', '#4F772D'),
    },
    {
        'category_slug': 'drinks',
        'name': 'Mango Lassi',
        'slug': 'mango-lassi',
        'price': Decimal('4.95'),
        'description': (
            'Velvety Alphonso mango blended with chilled cultured yogurt, a hint '
            'of crushed green cardamom, and toasted pistachio dust.'
        ),
        'style': 'lassi',
        'palette': ('#241B15', '#F4A261', '#E9C46A', '#2E6F40'),
    },
    {
        'category_slug': 'drinks',
        'name': 'Spiced Masala Chai',
        'slug': 'spiced-masala-chai',
        'price': Decimal('3.95'),
        'description': (
            'Single-estate Assam black tea slow-simmered with crushed ginger '
            'root, green cardamom pods, cinnamon bark, and frothy whole milk.'
        ),
        'style': 'chai',
        'palette': ('#1C1411', '#BC8A5F', '#E7BC91', '#FAF6F0'),
    },
]


def _render_dish_image(dest_path: Path, dish: dict) -> None:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 800, 600
    bg, primary, secondary, highlight = dish['palette']
    img = Image.new('RGB', (width, height), bg)
    draw = ImageDraw.Draw(img)
    rng = random.Random(dish['slug'])

    # Subtle warm radial vignette bands
    for step in range(8):
        pad_x = 30 + step * 28
        pad_y = 20 + step * 20
        shade = tuple(
            min(255, int(int(bg[i : i + 2], 16) + step * 4))
            for i in (1, 3, 5)
        )
        draw.ellipse(
            (pad_x, pad_y, width - pad_x, height - pad_y),
            fill=shade,
        )

    cx, cy = width // 2, height // 2
    style = dish['style']

    if style in ('biriyani', 'curry', 'noodles', 'kungpao'):
        # Ceramic bowl shadow and rim
        draw.ellipse((cx - 210, cy - 190, cx + 210, cy + 205), fill='#110C0A')
        draw.ellipse((cx - 200, cy - 200, cx + 200, cy + 190), fill='#F5EFE6')
        draw.ellipse((cx - 176, cy - 176, cx + 176, cy + 168), fill='#E3D7C7')
        draw.ellipse((cx - 166, cy - 166, cx + 166, cy + 158), fill=primary)

        if style == 'biriyani':
            for _ in range(180):
                rx = rng.randint(cx - 135, cx + 135)
                ry = rng.randint(cy - 135, cy + 125)
                if (rx - cx) ** 2 + (ry - cy) ** 2 < 140**2:
                    color = rng.choice([highlight, '#F3C669', secondary, '#FFFDF9'])
                    draw.ellipse((rx - 6, ry - 3, rx + 6, ry + 3), fill=color)
            for ox, oy in [(-50, -35), (45, -20), (-15, 45), (55, 40)]:
                draw.ellipse((cx + ox - 28, cy + oy - 20, cx + ox + 28, cy + oy + 20), fill=secondary)
            for lx, ly in [(-20, -60), (20, 15), (-65, 25), (10, -10)]:
                draw.ellipse((cx + lx - 10, cy + ly - 5, cx + lx + 10, cy + ly + 5), fill='#2E6F40')
        elif style == 'curry':
            draw.ellipse((cx - 150, cy - 150, cx + 150, cy + 142), fill=primary)
            for ox, oy in [(-48, -32), (38, -40), (50, 28), (-30, 42), (4, -4)]:
                draw.rounded_rectangle(
                    (cx + ox - 28, cy + oy - 22, cx + ox + 28, cy + oy + 22),
                    radius=12,
                    fill='#B64023',
                )
            draw.arc((cx - 95, cy - 90, cx + 95, cy + 85), 25, 285, fill=highlight, width=8)
            # Naan wedge on the side
            draw.polygon([(cx + 120, cy + 30), (cx + 225, cy + 110), (cx + 105, cy + 155)], fill='#EDD5B1')
        elif style == 'noodles':
            for offset in range(-110, 120, 14):
                draw.arc(
                    (cx - 135, cy + offset - 45, cx + 135, cy + offset + 45),
                    15,
                    165,
                    fill=primary,
                    width=7,
                )
            for px, py in [(-60, -45), (40, -55), (65, 20), (-45, 55), (5, 10)]:
                draw.ellipse((cx + px - 14, cy + py - 9, cx + px + 14, cy + py + 9), fill=secondary)
                draw.ellipse((cx + px + 15, cy + py - 6, cx + px + 29, cy + py + 4), fill=highlight)
            # Chopsticks
            draw.line((cx + 30, cy - 180, cx + 220, cy - 40), fill='#3B2618', width=9)
            draw.line((cx + 60, cy - 190, cx + 235, cy - 65), fill='#4E3422', width=9)
        else:  # kungpao
            for ox, oy in [(-55, -40), (20, -60), (65, -10), (-40, 35), (30, 50), (-5, -5)]:
                draw.rounded_rectangle(
                    (cx + ox - 26, cy + oy - 22, cx + ox + 26, cy + oy + 22),
                    radius=10,
                    fill=primary,
                )
            for _ in range(28):
                px = rng.randint(cx - 110, cx + 110)
                py = rng.randint(cy - 110, cy + 100)
                if (px - cx) ** 2 + (py - cy) ** 2 < 120**2:
                    draw.ellipse((px - 8, py - 5, px + 8, py + 5), fill=secondary)
            for sx, sy in [(-75, 10), (50, -35), (0, 65)]:
                draw.ellipse((cx + sx - 12, cy + sy - 6, cx + sx + 12, cy + sy + 6), fill=highlight)

    elif style in ('pizza', 'margherita'):
        # Wooden peel + crust
        draw.rounded_rectangle((cx - 210, cy - 205, cx + 210, cy + 205), radius=190, fill='#5C3A21')
        draw.ellipse((cx - 190, cy - 190, cx + 190, cy + 190), fill=primary)
        draw.ellipse((cx - 165, cy - 165, cx + 165, cy + 165), fill='#C83E2B')
        draw.ellipse((cx - 154, cy - 154, cx + 154, cy + 154), fill='#F5D78E')
        # Slice lines
        for x1, y1, x2, y2 in [
            (cx - 160, cy, cx + 160, cy),
            (cx, cy - 160, cx, cy + 160),
            (cx - 115, cy - 115, cx + 115, cy + 115),
            (cx - 115, cy + 115, cx + 115, cy - 115),
        ]:
            draw.line((x1, y1, x2, y2), fill='#B87333', width=4)
        if style == 'pizza':
            for ox, oy in [
                (-65, -75), (65, -70), (-95, 15), (90, 20),
                (-45, 80), (55, 85), (0, -25), (-15, 35),
            ]:
                draw.ellipse((cx + ox - 24, cy + oy - 24, cx + ox + 24, cy + oy + 24), fill=secondary)
                draw.ellipse((cx + ox - 16, cy + oy - 16, cx + ox + 16, cy + oy + 16), fill='#9E2A22')
        else:
            for ox, oy in [(-70, -60), (65, -65), (-65, 65), (65, 60), (0, 0)]:
                draw.ellipse((cx + ox - 26, cy + oy - 22, cx + ox + 26, cy + oy + 22), fill='#FFFDF7')
                draw.ellipse((cx + ox - 10, cy + oy - 20, cx + ox + 16, cy + oy + 4), fill=highlight)

    elif style == 'burger':
        # Plate
        draw.ellipse((cx - 210, cy - 120, cx + 210, cy + 195), fill='#F5EFE6')
        draw.ellipse((cx - 180, cy - 95, cx + 180, cy + 170), fill='#E8DFD1')
        # Bottom bun
        draw.rounded_rectangle((cx - 125, cy + 75, cx + 125, cy + 128), radius=24, fill=primary)
        # Patty
        draw.rounded_rectangle((cx - 135, cy + 25, cx + 135, cy + 80), radius=22, fill='#592E1F')
        # Melted cheese
        draw.polygon(
            [(cx - 132, cy + 25), (cx + 132, cy + 25), (cx + 115, cy + 58), (cx, cy + 45), (cx - 115, cy + 60)],
            fill='#F4B942',
        )
        # Lettuce & tomato
        draw.rounded_rectangle((cx - 138, cy + 4, cx + 138, cy + 28), radius=12, fill=highlight)
        draw.rounded_rectangle((cx - 120, cy - 16, cx + 120, cy + 8), radius=10, fill=secondary)
        # Top brioche bun
        draw.chord((cx - 130, cy - 115, cx + 130, cy + 70), 180, 360, fill=primary)
        # Sesame seeds
        for sx, sy in [(-65, -75), (-20, -90), (25, -82), (70, -68), (-40, -55), (45, -52)]:
            draw.ellipse((cx + sx - 5, cy + sy - 3, cx + sx + 5, cy + sy + 3), fill='#FFF6DF')

    elif style == 'samosa':
        draw.ellipse((cx - 205, cy - 165, cx + 205, cy + 175), fill='#FAF3E8')
        draw.ellipse((cx - 175, cy - 140, cx + 175, cy + 150), fill='#EDE1CF')
        # Three crisp golden samosa triangles
        for pts in [
            [(cx - 140, cy + 55), (cx - 55, cy - 105), (cx + 25, cy + 55)],
            [(cx - 25, cy + 85), (cx + 60, cy - 85), (cx + 145, cy + 85)],
            [(cx - 85, cy + 110), (cx + 5, cy - 45), (cx + 90, cy + 110)],
        ]:
            draw.polygon(pts, fill=primary, outline=secondary)
        # Mint chutney bowl
        draw.ellipse((cx - 155, cy - 115, cx - 75, cy - 35), fill='#2A1E1A')
        draw.ellipse((cx - 145, cy - 105, cx - 85, cy - 45), fill=highlight)

    elif style == 'fries':
        draw.ellipse((cx - 200, cy - 165, cx + 200, cy + 175), fill='#F5EFE6')
        # Crispy fries fan
        for idx in range(-6, 7):
            x = cx + idx * 18
            top_y = cy - 110 + abs(idx) * 8
            draw.rounded_rectangle((x - 10, top_y, x + 10, cy + 85), radius=5, fill=primary)
            draw.rounded_rectangle((x - 6, top_y + 4, x + 6, cy + 80), radius=4, fill=secondary)
        # Craft carton
        draw.polygon(
            [(cx - 115, cy - 10), (cx + 115, cy - 10), (cx + 85, cy + 130), (cx - 85, cy + 130)],
            fill='#C84B31',
        )
        # Chives
        for _ in range(18):
            gx = rng.randint(cx - 85, cx + 85)
            gy = rng.randint(cy - 90, cy - 10)
            draw.ellipse((gx - 6, gy - 3, gx + 6, gy + 3), fill=highlight)

    elif style == 'skewer':
        draw.ellipse((cx - 210, cy - 175, cx + 210, cy + 175), fill='#FAF3E8')
        draw.ellipse((cx - 180, cy - 150, cx + 180, cy + 150), fill='#E8DCC8')
        for row_y in (cy - 55, cy + 45):
            draw.line((cx - 160, row_y, cx + 160, row_y), fill='#8D6E63', width=6)
            for idx, col_x in enumerate(range(cx - 105, cx + 115, 52)):
                color = primary if idx % 2 == 0 else highlight
                draw.rounded_rectangle(
                    (col_x - 20, row_y - 24, col_x + 20, row_y + 24),
                    radius=8,
                    fill=color,
                )
        draw.ellipse((cx + 85, cy - 120, cx + 150, cy - 55), fill=secondary)

    elif style in ('lassi', 'chai'):
        # Coaster
        draw.ellipse((cx - 135, cy + 110, cx + 135, cy + 185), fill='#D9C7B2')
        if style == 'lassi':
            # Tall glass
            draw.polygon(
                [(cx - 80, cy - 130), (cx + 80, cy - 130), (cx + 58, cy + 145), (cx - 58, cy + 145)],
                fill='#FFF8EE',
            )
            draw.polygon(
                [(cx - 72, cy - 95), (cx + 72, cy - 95), (cx + 52, cy + 135), (cx - 52, cy + 135)],
                fill=primary,
            )
            draw.ellipse((cx - 72, cy - 110, cx + 72, cy - 80), fill=secondary)
            # Straw & mint leaf
            draw.line((cx + 15, cy - 75, cx + 65, cy - 195), fill='#C84B31', width=10)
            draw.ellipse((cx - 32, cy - 125, cx + 6, cy - 98), fill=highlight)
        else:
            # Ceramic mug + saucer
            draw.ellipse((cx - 125, cy + 85, cx + 125, cy + 165), fill='#E8DDD0')
            draw.arc((cx + 55, cy - 45, cx + 130, cy + 65), -90, 90, fill=highlight, width=16)
            draw.rounded_rectangle((cx - 85, cy - 80, cx + 85, cy + 115), radius=26, fill=highlight)
            draw.ellipse((cx - 74, cy - 96, cx + 74, cy - 54), fill=primary)
            # Steam curls
            for sx in (-35, 0, 35):
                draw.arc((cx + sx - 16, cy - 165, cx + sx + 16, cy - 105), 110, 260, fill='#EFE6DC', width=5)

    img.save(dest_path, format='PNG', optimize=True)


class Command(BaseCommand):
    help = 'Idempotently seed menu categories, dishes with food images, and HOT50 coupon.'

    def handle(self, *args, **options):
        media_root = Path(settings.MEDIA_ROOT)
        categories_by_slug = {}

        for cat_data in CATEGORIES:
            slug = cat_data['slug']
            existing = (
                Category.objects.filter(slug=slug).first()
                or Category.objects.filter(name__iexact=cat_data['name']).first()
            )
            if existing:
                if existing.slug != slug:
                    existing.slug = slug
                    existing.save(update_fields=['slug'])
                category = existing
            else:
                category = Category.objects.create(name=cat_data['name'], slug=slug)
            categories_by_slug[slug] = category

        created_count = 0
        updated_count = 0
        for dish in DISHES:
            rel_image = f"products/seed/{dish['slug']}.png"
            dest_path = media_root / 'products' / 'seed' / f"{dish['slug']}.png"
            if not dest_path.exists():
                _render_dish_image(dest_path, dish)

            _, created = Product.objects.update_or_create(
                slug=dish['slug'],
                defaults={
                    'category': categories_by_slug[dish['category_slug']],
                    'name': dish['name'],
                    'description': dish['description'],
                    'price': dish['price'],
                    'available': True,
                    'image': rel_image,
                },
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

        Coupon.objects.get_or_create(
            code='HOT50',
            defaults={
                'discount_percent': 50,
                'active': True,
                'description': '50% off with code HOT50',
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {len(categories_by_slug)} categories and {len(DISHES)} dishes '
                f'(created={created_count}, updated={updated_count}) plus HOT50 coupon.'
            )
        )
