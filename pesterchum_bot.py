import discord
from discord.ext import commands
import asyncio
import json
import os

# ------------ CONFIG ------------
TOKEN = "PUT_YOUR_BOT_TOKEN_HERE"  # Replace with your actual bot token
DATA_FILE = "pesterchum_data.json"
PREFIX = "!"
PERMISSIONS_INTEGER = 139788235872
APP_ID = 1405966306087407737
PUBLIC_KEY = "2718fa13ac596e234e4789ffd8c3bbfc818a7d7d32cbd67c2370f547907b0a84"

# ------------ DISCORD INTENTS ------------
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)

# ------------ DATA HANDLING ------------
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w") as f:
        json.dump({"users": {}, "conversations": {}}, f)

def load_data():
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

# ------------ BOT EVENTS ------------
@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user.name}")
    print(f"🔗 Invite URL: https://discord.com/oauth2/authorize?client_id={APP_ID}&permissions={PERMISSIONS_INTEGER}&scope=bot")
    print("------")

# ------------ REGISTER COMMAND ------------
@bot.command()
async def register(ctx, handle: str, initials: str, species: str):
    """Register your Pesterchum profile."""
    data = load_data()
    user_id = str(ctx.author.id)

    data["users"][user_id] = {
        "handle": handle,
        "initials": initials.upper(),
        "species": species.lower(),
        "quirk": None,  # placeholder for typing quirk
        "server_id": ctx.guild.id
    }

    save_data(data)

    # Homestuck-style introduction
    intro_msg = (
        f"==> Welcome, **{handle}** ({initials.upper()})\n"
        f"-- {handle} [{initials.upper()}] has connected to Pesterchum --\n\n"
        "📜 **How to begin pestering someone:**\n"
        f"1. Type `!list` to see all registered users in **{ctx.guild.name}**.\n"
        "2. Type `!pester <initials>` to start pestering or trolling someone.\n"
        "   - Example: `!pester GC`\n"
        "3. Chat will relay automatically until someone uses `!stop`.\n\n"
        "⚙ **How to set your typing quirk:**\n"
        "Use `!quirk <rule>` to set how your messages are transformed.\n"
        "   - Example: `!quirk lowercase` or `!quirk e->3`\n"
        "Use `!quirk none` to disable quirks."
    )

    await ctx.send(intro_msg)

# ------------ QUIRK COMMAND ------------
@bot.command()
async def quirk(ctx, *, rule: str):
    """Set or remove your typing quirk."""
    data = load_data()
    user_id = str(ctx.author.id)

    if user_id not in data["users"]:
        await ctx.send("⚠️ You must register first with `!register`.")
        return

    if rule.lower() == "none":
        data["users"][user_id]["quirk"] = None
        save_data(data)
        await ctx.send("✅ Typing quirk removed.")
        return

    data["users"][user_id]["quirk"] = rule
    save_data(data)
    await ctx.send(f"✅ Typing quirk set to: `{rule}`")

# ------------ APPLY QUIRK FUNCTION ------------
def apply_quirk(message: str, quirk: str) -> str:
    """Transforms a message based on user's quirk rule."""
    if not quirk or quirk.lower() == "none":
        return message

    if quirk.lower() == "lowercase":
        return message.lower()
    if quirk.lower() == "uppercase":
        return message.upper()
    if "->" in quirk:
        before, after = quirk.split("->", 1)
        return message.replace(before, after)

    return message  # default if unrecognized

# ------------ LIST USERS ------------
@bot.command()
async def list(ctx):
    """List registered users in this server."""
    data = load_data()
    server_users = [
        f"{u['initials']} ({u['handle']}) - {u['species']}"
        for u in data["users"].values()
        if u["server_id"] == ctx.guild.id
    ]

    if not server_users:
        await ctx.send("📭 No registered users in this server.")
        return

    await ctx.send("**Registered users:**\n" + "\n".join(server_users))

# ------------ START CONVERSATION ------------
@bot.command()
async def pester(ctx, target_initials: str):
    """Start a pester/troll conversation."""
    data = load_data()
    user_id = str(ctx.author.id)

    if user_id not in data["users"]:
        await ctx.send("⚠️ You must register first using `!register`.")
        return

    target_user_id = None
    for uid, u in data["users"].items():
        if u["initials"].upper() == target_initials.upper() and u["server_id"] == ctx.guild.id:
            target_user_id = uid
            break

    if not target_user_id:
        await ctx.send("⚠️ No user with those initials found in this server.")
        return

    initiator = data["users"][user_id]
    target = data["users"][target_user_id]

    convo_type = "pestering" if initiator["species"] == "human" else "trolling"

    data["conversations"][user_id] = target_user_id
    data["conversations"][target_user_id] = user_id
    save_data(data)

    await ctx.send(f"💬 **{initiator['initials']}** began {convo_type} **{target['initials']}**.")

    # Send intro DM to target
    target_user = await bot.fetch_user(int(target_user_id))
    await target_user.send(f"💬 **{initiator['initials']}** began {convo_type} you.")

# ------------ STOP CONVERSATION ------------
@bot.command()
async def stop(ctx):
    """Stop the current conversation."""
    data = load_data()
    user_id = str(ctx.author.id)

    if user_id not in data["conversations"]:
        await ctx.send("⚠️ You're not in a conversation.")
        return

    partner_id = data["conversations"][user_id]
    del data["conversations"][user_id]
    if partner_id in data["conversations"]:
        del data["conversations"][partner_id]

    save_data(data)
    await ctx.send(f"❌ **{ctx.author.display_name}** ceased pestering/trolling.")

# ------------ MESSAGE RELAY WITH QUIRKS ------------
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    data = load_data()
    user_id = str(message.author.id)

    if user_id in data["conversations"]:
        partner_id = data["conversations"][user_id]
        partner = await bot.fetch_user(int(partner_id))
        user_info = data["users"][user_id]

        # Apply typing quirk if set
        transformed_msg = apply_quirk(message.content, user_info.get("quirk"))

        chat_line = f"{user_info['initials']}: {transformed_msg}"

        async with message.channel.typing():
            await asyncio.sleep(min(len(message.content) * 0.05, 3))
            await partner.send(chat_line)

        return  # Avoid treating this as a command

    await bot.process_commands(message)

# ------------ RUN BOT ------------
bot.run(TOKEN)
