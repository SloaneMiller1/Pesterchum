import discord
from discord.ext import commands
import json
import re

TOKEN = "YOUR_DISCORD_BOT_TOKEN"
PREFIX = "!"
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)

# Load quirks
with open("quirks.json", "r") as f:
    quirks = json.load(f)

# User profiles
profiles = {}
active_chats = {}

# Create Pesterchum setup channel
@bot.event
async def on_ready():
    guild = discord.utils.get(bot.guilds)  # first guild
    setup_channel = discord.utils.get(guild.channels, name="pesterchum-setup")
    if not setup_channel:
        setup_channel = await guild.create_text_channel("pesterchum-setup")
    await setup_channel.send(
        "**Welcome to Pesterchum!**\n"
        "1️⃣ Type `!create_account <username>` to make your Pesterchum account.\n"
        "2️⃣ Use `!set_color <color>` to pick your text color.\n"
        "3️⃣ Use `!set_quirk <quirk_name>` to pick your typing quirk.\n"
        "Type `!list_quirks` to see available quirks."
    )
    print(f"Bot connected as {bot.user}")

# Create account
@bot.command()
async def create_account(ctx, username: str):
    profiles[ctx.author.id] = {
        "username": username,
        "color": None,
        "quirk": None
    }
    await ctx.send(f"✅ Pesterchum account created! Username: `{username}`")

# Set text color (role-based)
@bot.command()
async def set_color(ctx, color: str):
    if ctx.author.id not in profiles:
        return await ctx.send("❌ You need to create an account first with `!create_account`.")

    role = discord.utils.get(ctx.guild.roles, name=color)
    if not role:
        role = await ctx.guild.create_role(name=color, colour=discord.Colour.from_str(color))
    await ctx.author.add_roles(role)
    profiles[ctx.author.id]["color"] = color
    await ctx.send(f"🎨 Your Pesterchum text color is now `{color}`.")

# List quirks
@bot.command()
async def list_quirks(ctx):
    await ctx.send("Available quirks: " + ", ".join(quirks.keys()))

# Set quirk
@bot.command()
async def set_quirk(ctx, quirk_name: str):
    if ctx.author.id not in profiles:
        return await ctx.send("❌ You need to create an account first.")
    if quirk_name not in quirks:
        return await ctx.send("❌ Invalid quirk. Use `!list_quirks`.")
    profiles[ctx.author.id]["quirk"] = quirk_name
    await ctx.send(f"💬 Typing quirk set to `{quirk_name}`.")

# Start pestering
@bot.command()
async def pester(ctx, member: discord.Member):
    if ctx.author.id not in profiles:
        return await ctx.send("❌ Create an account first with `!create_account`.")
    if member.id not in profiles:
        return await ctx.send("❌ That user doesn’t have a Pesterchum account.")

    chat_key = frozenset([ctx.author.id, member.id])
    if chat_key in active_chats:
        return await ctx.send("⚠️ You’re already pestering this user.")

    active_chats[chat_key] = True
    await ctx.send(f"📨 {ctx.author.mention} is now pestering {member.mention}.")

# End pestering
@bot.command()
async def end_chat(ctx):
    ended = None
    for key in list(active_chats.keys()):
        if ctx.author.id in key:
            ended = key
            del active_chats[key]
            users = [bot.get_user(uid) for uid in key]
            await ctx.send(f"❌ Chat ended between {users[0].mention} and {users[1].mention}.")
            break
    if not ended:
        await ctx.send("⚠️ You’re not in a pester session.")

# Apply quirks to messages in active chats
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Apply quirk if in active chat
    for key in active_chats:
        if message.author.id in key:
            quirk_name = profiles[message.author.id]["quirk"]
            if quirk_name and quirk_name in quirks:
                for rule in quirks[quirk_name]:
                    pattern = rule["pattern"]
                    repl = rule["replace"]
                    message.content = re.sub(pattern, repl, message.content)
            break

    await bot.process_commands(message)

bot.run(TOKEN)
