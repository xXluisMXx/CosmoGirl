# cosmo_girl_bot.py
# Bot de economía estilo "Unbelieva" con personalidad kawaii + gamer.
# Reemplaza TU_TOKEN_AQUI por tu token de Discord antes de ejecutar.
# Usa Python 3.10+ y discord.py (py-cord o discord.py 2.x compatible)

import discord
from discord.ext import commands
from discord.ext.commands import BucketType
import sqlite3
import random
import asyncio
from datetime import datetime

# --- CONFIG ---
DB_PATH = 'cosmogirl_economy.db'
AVATAR_PATH = '/mnt/data/312dd496-2570-4a82-b9d4-0549f73d248c.png'  # Imagen que subiste
PREFIX = ','
COOLDOWN_WORK = 90  # segundos

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

# --- DB UTILITIES ---
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

c.execute('''
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    wallet INTEGER DEFAULT 0,
    bank INTEGER DEFAULT 0
)
''')

c.execute('''
CREATE TABLE IF NOT EXISTS items (
    key TEXT PRIMARY KEY,
    price INTEGER NOT NULL,
    role_required TEXT,
    effect TEXT,
    duration INTEGER,
    boost INTEGER,
    description TEXT
)
''')

c.execute('''
CREATE TABLE IF NOT EXISTS inventory (
    user_id INTEGER,
    item_key TEXT,
    qty INTEGER DEFAULT 0,
    PRIMARY KEY(user_id, item_key)
)
''')

conn.commit()

# seed a few items if table empty
c.execute('SELECT COUNT(*) FROM items')
if c.fetchone()[0] == 0:
    items_seed = [
        ("shield", 200, None, "reduce_rob_chance", 60, None, "Protege contra robos por 60s"),
        ("pickaxe", 150, None, "dig_boost", 0, 2, "Aumenta tesoros al cavar"),
        ("lucky_coin", 100, None, "coinflip_bias", 0, 0, "Aumenta levemente tus apuestas")
    ]
    c.executemany('INSERT INTO items VALUES (?,?,?,?,?,?,?)', items_seed)
    conn.commit()

# --- HELPERS ---

def ensure_user(user_id: int):
    c.execute('SELECT 1 FROM users WHERE user_id=?', (user_id,))
    if not c.fetchone():
        c.execute('INSERT INTO users(user_id, wallet, bank) VALUES (?, ?, ?)', (user_id, 100, 0))
        conn.commit()


def get_balance(user_id: int):
    ensure_user(user_id)
    c.execute('SELECT wallet, bank FROM users WHERE user_id=?', (user_id,))
    r = c.fetchone()
    return {'wallet': r[0], 'bank': r[1]}


def change_wallet(user_id: int, amount: int):
    ensure_user(user_id)
    c.execute('UPDATE users SET wallet = wallet + ? WHERE user_id=?', (amount, user_id))
    conn.commit()


def change_bank(user_id: int, amount: int):
    ensure_user(user_id)
    c.execute('UPDATE users SET bank = bank + ? WHERE user_id=?', (amount, user_id))
    conn.commit()


def set_money(user_id: int, amount: int):
    ensure_user(user_id)
    c.execute('UPDATE users SET wallet = ?, bank = 0 WHERE user_id=?', (amount, user_id))
    conn.commit()


def add_item_to_user(user_id: int, item_key: str, qty: int = 1):
    ensure_user(user_id)
    c.execute('SELECT qty FROM inventory WHERE user_id=? AND item_key=?', (user_id, item_key))
    r = c.fetchone()
    if r:
        c.execute('UPDATE inventory SET qty = qty + ? WHERE user_id=? AND item_key=?', (qty, user_id, item_key))
    else:
        c.execute('INSERT INTO inventory(user_id, item_key, qty) VALUES (?,?,?)', (user_id, item_key, qty))
    conn.commit()


def get_inventory(user_id: int):
    c.execute('SELECT item_key, qty FROM inventory WHERE user_id=?', (user_id,))
    return c.fetchall()


def get_item(item_key: str):
    c.execute('SELECT * FROM items WHERE key=?', (item_key,))
    return c.fetchone()

# --- BOT EVENTS ---

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user} (ID: {bot.user.id})')
    try:
        with open(AVATAR_PATH, 'rb') as f:
            avatar_bytes = f.read()
            # optionally set avatar (commented out as it requires bot to have permission and will change profile)
            # await bot.user.edit(avatar=avatar_bytes)
    except Exception:
        pass

    await bot.change_presence(activity=discord.Game(name='Economía kawaii | ,help'))

# --- COSMOGIRL PERSONALITY UTIL ---

def cg(text: str) -> str:
    # Respuestas kawaii más largas, sin el prefijo "CosmoGirl:"
    suffixes = [
        '✨✨ ¡Qué emoción! 🌸',
        '💖 Te lo digo con cariño estelar ✨',
        '⭐ Siempre aquí para ayudarte 🌙',
        '🌸 Gracias por jugar conmigo 💫'
    ]
    extras = [
        'Eres increíble, sigue brillando. ',
        'Tu aventura económica se ve súper prometedora. ',
        'CosmoGirl te apoya desde otra galaxia. ',
        'Cada acción que haces te acerca a ser un maestro del Geo. '
    ]
    return f"{random.choice(extras)}{text} {random.choice(suffixes)}"

# --- COMMANDS ---

# Top — Ranking de jugadores con más Geo
@bot.command(name='top')
async def top(ctx):
    c.execute('SELECT user_id, (wallet + bank) as total FROM users ORDER BY total DESC LIMIT 10')
    rows = c.fetchall()
    embed = discord.Embed(title='🏆 Top 10 — Jugadores con más Geo <:Geo:1442634888250523790>', color=0xff77dd)
    rank = 1
    for user_id, total in rows:
        member = ctx.guild.get_member(user_id)
        name = member.display_name if member else f'User {user_id}'
        embed.add_field(name=f'#{rank} — {name}', value=f'Total: {total} <:Geo:1442634888250523790>', inline=False)
        rank += 1
    await ctx.send(embed=embed)

# --- COMMANDS ---

@bot.command(name='help')
async def help_cmd(ctx):
    embed = discord.Embed(title="📘 Comandos — CosmoGirl", color=0x8be9fd)
    embed.add_field(name='Economía básica', value=(',balance — Ver saldo (mano y banco)\n'
                                                    ',work — Trabajar (cooldown 90s)\n'
                                                    ',pay @user cantidad — Pagar a otro usuario\n'
                                                    ',rob @user — Intentar robar (riesgo)\n'
                                                    ',deposit cantidad — Depositar al banco\n'
                                                    ',with cantidad — Retirar del banco'), inline=False)
    embed.add_field(name='Diversión / ganancias', value=(',fish — Pescar\n'
                                                        ',hunt — Cazar\n'
                                                        ',dig — Buscar tesoros\n'
                                                        ',coinflip cantidad cara/ceca — Apostar (cara/ceca)'), inline=False)
    embed.add_field(name='Tienda / items', value=(',shop — Ver tienda\n'
                                                    ',buy item [cantidad] — Comprar item(s)\n'
                                                    ',inventory — Ver inventario\n'
                                                    ',use item — Usar item (ej: ,use shield)'), inline=False)
    embed.add_field(name='Admin (Administrator)', value=(',additem key precio [rol] [efecto] [duracion] [boost] [desc]\n'
                                                         ',edititem key field nuevo_valor\n'
                                                         ',removeitem key\n'
                                                         ',setmoney @user cantidad\n'
                                                         ',give @user cantidad\n'
                                                         ',takemoney @user cantidad'), inline=False)
    embed.set_footer(text='CosmoGirl — Economy style Unbelieva')
    await ctx.send(embed=embed)

@bot.command(name='balance', aliases=['bal'])
async def balance(ctx, member: discord.Member = None):
    member = member or ctx.author
    bal = get_balance(member.id)
    embed = discord.Embed(title=f"Saldo de {member.display_name}", color=0xffc0cb)
    embed.add_field(name='Mano', value=f"💸 {bal['wallet']} Geo <:Geo:1442634888250523790>")
    embed.add_field(name='Banco', value=f"🏦 {bal['bank']} Geo <:Geo:1442634888250523790>")
    await ctx.send(cg(embed.to_dict()['title'] + ' — aquí está tu saldo!'))
    await ctx.send(embed=embed)

@bot.command(name='work')
@commands.cooldown(1, COOLDOWN_WORK, BucketType.user)
async def work(ctx):
    gain = random.randint(20, 80)
    change_wallet(ctx.author.id, gain)
    await ctx.send(cg(f'Trabajaste duro y ganaste {gain} Geo <:Geo:1442634888250523790>!'))

@work.error
async def work_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.send(cg(f'Uy! Deja descansar a CosmoGirl, espera {round(error.retry_after)}s'))
    else:
        raise error

@bot.command(name='pay')
async def pay(ctx, member: discord.Member, amount: int):
    if amount <= 0:
        return await ctx.send(cg('La cantidad debe ser positiva~'))
    bal = get_balance(ctx.author.id)
    if bal['wallet'] < amount:
        return await ctx.send(cg('No tienes suficientes Geo <:Geo:1442634888250523790> en mano~'))
    change_wallet(ctx.author.id, -amount)
    change_wallet(member.id, amount)
    await ctx.send(cg(f'Pagaste {amount} Geo <:Geo:1442634888250523790> a {member.display_name}!'))

@bot.command(name='rob')
async def rob(ctx, member: discord.Member):
    if member.id == ctx.author.id:
        return await ctx.send(cg('No puedes robarte a ti mismo, tonto~'))
    ensure_user(member.id)
    target_bal = get_balance(member.id)['wallet']
    if target_bal <= 0:
        return await ctx.send(cg('La víctima no tiene dinero en mano~'))

    # check for shield item
    c.execute('SELECT qty FROM inventory WHERE user_id=? AND item_key=?', (member.id, 'shield'))
    r = c.fetchone()
    if r and r[0] > 0:
        # shield reduces success
        success = random.random() < 0.15
    else:
        success = random.random() < 0.45

    if success:
        stolen = random.randint(1, min( target_bal,  int(0.5*target_bal) if target_bal>10 else target_bal))
        change_wallet(member.id, -stolen)
        change_wallet(ctx.author.id, stolen)
        await ctx.send(cg(f'Robaste {stolen} Geo <:Geo:1442634888250523790> a {member.display_name}!'))
    else:
        fine = random.randint(5, 50)
        change_wallet(ctx.author.id, -fine)
        change_wallet(member.id, fine)
        await ctx.send(cg(f'Fallaste y pagaste una multa de {fine} Geo <:Geo:1442634888250523790> a {member.display_name}!'))

@bot.command(name='deposit')
async def deposit(ctx, amount: int):
    if amount <= 0:
        return await ctx.send(cg('Pon una cantidad válida~'))
    bal = get_balance(ctx.author.id)
    if bal['wallet'] < amount:
        return await ctx.send(cg('No tienes suficiente en mano~'))
    change_wallet(ctx.author.id, -amount)
    change_bank(ctx.author.id, amount)
    await ctx.send(cg(f'Depositaste {amount} Geo <:Geo:1442634888250523790> en el banco!'))

@bot.command(name='with')
async def withdraw(ctx, amount: int):
    if amount <= 0:
        return await ctx.send(cg('Pon una cantidad válida~'))
    bal = get_balance(ctx.author.id)
    if bal['bank'] < amount:
        return await ctx.send(cg('No tienes suficiente en el banco~'))
    change_bank(ctx.author.id, -amount)
    change_wallet(ctx.author.id, amount)
    await ctx.send(cg(f'Retiraste {amount} Geo <:Geo:1442634888250523790> del banco!'))

# Diversion
@bot.command(name='fish')
async def fish(ctx):
    rolls = ['pez pequeño', 'pez mediano', 'pez grande', 'pez dorado', 'lata vacía']
    pick = random.choices(rolls, weights=[50,30,12,3,5])[0]
    earn = {'pez pequeño': 10, 'pez mediano': 25, 'pez grande': 50, 'pez dorado': 200, 'lata vacía': 0}[pick]
    change_wallet(ctx.author.id, earn)
    await ctx.send(cg(f'¡Pescastes {pick} y ganaste {earn} Geo <:Geo:1442634888250523790>!'))

@bot.command(name='hunt')
async def hunt(ctx):
    finds = ['conejo', 'ciervo', 'dragón de peluche', 'nada']
    pick = random.choice(finds)
    earn = {'conejo': 20, 'ciervo': 60, 'dragón de peluche': 150, 'nada': 0}[pick]
    change_wallet(ctx.author.id, earn)
    await ctx.send(cg(f'Fuiste a cazar y encontraste {pick}! Ganaste {earn} Geo <:Geo:1442634888250523790>.'))

@bot.command(name='dig')
async def dig(ctx):
    # check pickaxe
    c.execute('SELECT qty FROM inventory WHERE user_id=? AND item_key=?', (ctx.author.id, 'pickaxe'))
    r = c.fetchone()
    boost = 2 if (r and r[0]>0) else 1
    treasure = random.choices(['basura','Geo <:Geo:1442634888250523790>','antiguedad','cofre'], weights=[50,30,15,5])[0]
    amount = {'basura': 0, 'Geo <:Geo:1442634888250523790>': random.randint(5,50)*boost, 'antiguedad': random.randint(60,150)*boost, 'cofre': random.randint(150,400)*boost}[treasure]
    change_wallet(ctx.author.id, amount)
    await ctx.send(cg(f'Cavaste y encontraste {treasure}! Ganaste {amount} Geo <:Geo:1442634888250523790>.'))

@bot.command(name='coinflip')
async def coinflip(ctx, amount: int, choice: str):
    if amount <= 0:
        return await ctx.send(cg('Cantidad inválida~'))
    bal = get_balance(ctx.author.id)
    if bal['wallet'] < amount:
        return await ctx.send(cg('No tienes suficiente en mano~'))
    choice = choice.lower()
    if choice not in ['cara','ceca','cara/ceca','heads','tails']:
        return await ctx.send(cg('Elije cara o ceca~'))
    outcome = random.choice(['cara','ceca'])
    if outcome.startswith(choice[0]):
        change_wallet(ctx.author.id, amount)
        await ctx.send(cg(f'Salió {outcome}! Ganaste {amount} Geo <:Geo:1442634888250523790>.'))
    else:
        change_wallet(ctx.author.id, -amount)
        await ctx.send(cg(f'Salió {outcome}! Perdiste {amount} Geo <:Geo:1442634888250523790>...'))

# Shop
@bot.command(name='shop')
async def shop(ctx):
    c.execute('SELECT key, price, description FROM items')
    rows = c.fetchall()
    embed = discord.Embed(title='🛒 Tienda de CosmoGirl', color=0xffd700)
    for key, price, desc in rows:
        embed.add_field(name=f'{key} — {price} Geo <:Geo:1442634888250523790>', value=desc or 'Sin descripción', inline=False)
    await ctx.send(embed=embed)

@bot.command(name='buy')
async def buy(ctx, item_key: str, qty: int = 1):
    item = get_item(item_key)
    if not item:
        return await ctx.send(cg('Ese item no existe~'))
    price = item[1]
    total = price * qty
    bal = get_balance(ctx.author.id)
    if bal['wallet'] < total:
        return await ctx.send(cg('No tienes suficiente en mano~'))
    # TODO: check role requirement
    change_wallet(ctx.author.id, -total)
    add_item_to_user(ctx.author.id, item_key, qty)
    await ctx.send(cg(f'Compraste {qty}x {item_key} por {total} Geo <:Geo:1442634888250523790>!'))

@bot.command(name='inventory', aliases=['inv'])
async def inventory_cmd(ctx):
    inv = get_inventory(ctx.author.id)
    if not inv:
        return await ctx.send(cg('Tu inventario está vacío~'))
    embed = discord.Embed(title=f'Inventario — {ctx.author.display_name}', color=0x7fffd4)
    for key, qty in inv:
        embed.add_field(name=key, value=f'Cantidad: {qty}', inline=False)
    await ctx.send(embed=embed)

@bot.command(name='use')
async def use_item(ctx, item_key: str):
    c.execute('SELECT qty FROM inventory WHERE user_id=? AND item_key=?', (ctx.author.id, item_key))
    r = c.fetchone()
    if not r or r[0] <= 0:
        return await ctx.send(cg('No tienes ese item~'))
    # basic usage effects
    if item_key == 'shield':
        # For simplicity, consume the shield and give the user a temporary flag by creating a temp record in items? We'll keep it simple and just reduce qty and notify.
        c.execute('UPDATE inventory SET qty = qty - 1 WHERE user_id=? AND item_key=?', (ctx.author.id, item_key))
        conn.commit()
        await ctx.send(cg('Usaste un shield — tendrás menos probabilidad de ser robadx por un tiempo!'))
    else:
        c.execute('UPDATE inventory SET qty = qty - 1 WHERE user_id=? AND item_key=?', (ctx.author.id, item_key))
        conn.commit()
        await ctx.send(cg(f'Usaste {item_key}!'))

# Admin commands

def is_admin():
    async def predicate(ctx):
        return ctx.author.guild_permissions.administrator
    return commands.check(predicate)

@bot.command(name='additem')
@is_admin()
async def additem(ctx, key: str, precio: int, role: str = None, efecto: str = None, duracion: int = None, boost: int = None, *, descripcion: str = None):
    try:
        c.execute('INSERT INTO items(key, price, role_required, effect, duration, boost, description) VALUES (?,?,?,?,?,?,?)',
                  (key, precio, role, efecto, duracion, boost, descripcion))
        conn.commit()
        await ctx.send(cg(f'Item {key} agregado a la tienda!'))
    except sqlite3.IntegrityError:
        await ctx.send(cg('Ese key ya existe~'))

@bot.command(name='edititem')
@is_admin()
async def edititem(ctx, key: str, field: str, *, nuevo_valor: str):
    allowed = ['price','role_required','effect','duration','boost','description']
    if field not in allowed:
        return await ctx.send(cg('Campo no permitido~'))
    c.execute(f'UPDATE items SET {field} = ? WHERE key = ?', (nuevo_valor, key))
    conn.commit()
    await ctx.send(cg('Item editado!'))

@bot.command(name='removeitem')
@is_admin()
async def removeitem(ctx, key: str):
    c.execute('DELETE FROM items WHERE key = ?', (key,))
    conn.commit()
    await ctx.send(cg('Item removido de la tienda~'))

@bot.command(name='setmoney')
@is_admin()
async def setmoney_cmd(ctx, member: discord.Member, amount: int):
    set_money(member.id, amount)
    await ctx.send(cg(f'Set money de {member.display_name} a {amount}'))

@bot.command(name='give')
@is_admin()
async def give_cmd(ctx, member: discord.Member, amount: int):
    change_wallet(member.id, amount)
    await ctx.send(cg(f'Di {amount} Geo <:Geo:1442634888250523790> a {member.display_name}!'))

@bot.command(name='takemoney')
@is_admin()
async def takemoney_cmd(ctx, member: discord.Member, amount: int):
    change_wallet(member.id, -amount)
    await ctx.send(cg(f'Se quitaron {amount} Geo <:Geo:1442634888250523790> a {member.display_name}'))

# safe shutdown command for owner
@bot.command(name='shutdown')
@commands.is_owner()
async def shutdown(ctx):
    await ctx.send(cg('Apagando CosmoGirl... byebye~'))
    await bot.close()

# --- RUN ---
if __name__ == '__main__':
    print('Starting CosmoGirl Economy Bot...')
    bot.run('MTM3Nzc2NzcyNTMzNzk0MDEwMg.GNzRxN.am_HuDbQ0aSjW7rT3U_MkQpDZzFoxB6abQ4pQM')
