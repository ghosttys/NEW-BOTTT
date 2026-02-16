import 
from discord.ext import commands
import os
import json
import random
import asyncio
import yt_dlp

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

TOKEN = "YOUR_BOT_TOKEN_HERE"

# ------------------------
# FILE STORAGE
# ------------------------

LEVEL_FILE = "levels.json"
ECO_FILE = "economy.json"


def load_data(file):
    if not os.path.exists(file):
        with open(file, "w") as f:
            json.dump({}, f)
    with open(file, "r") as f:
        return json.load(f)


def save_data(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=4)


levels = load_data(LEVEL_FILE)
economy = load_data(ECO_FILE)


# ------------------------
# BOT READY
# ------------------------

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")


# ------------------------
# AUTO REPLIES
# ------------------------

AUTO_REPLIES = {
    "hi": "Hello 👋",
    "help": "Use !help to see commands",
    "shop": "Check out our store 💰",
}


@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Auto reply
    msg = message.content.lower()

    if msg in AUTO_REPLIES:
        await message.channel.send(AUTO_REPLIES[msg])

    # Level system
    user_id = str(message.author.id)

    if user_id not in levels:
        levels[user_id] = {"xp": 0, "level": 1}

    levels[user_id]["xp"] += 5

    if levels[user_id]["xp"] >= levels[user_id]["level"] * 100:
        levels[user_id]["level"] += 1
        levels[user_id]["xp"] = 0
        await message.channel.send(
            f"🎉 {message.author.mention} leveled up to {levels[user_id]['level']}!"
        )

    save_data(LEVEL_FILE, levels)

    await bot.process_commands(message)


# ------------------------
# MODERATION
# ------------------------

@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason="No reason"):
    await member.kick(reason=reason)
    await ctx.send(f"✅ Kicked {member}")


@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason="No reason"):
    await member.ban(reason=reason)
    await ctx.send(f"🚫 Banned {member}")


@bot.command()
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount=10):
    await ctx.channel.purge(limit=amount+1)
    await ctx.send(f"🧹 Cleared {amount} messages", delete_after=3)


@bot.command()
@commands.has_permissions(moderate_members=True)
async def mute(ctx, member: discord.Member, minutes: int):
    await member.timeout(discord.utils.utcnow() + discord.timedelta(minutes=minutes))
    await ctx.send(f"🔇 Muted {member} for {minutes} minutes")


# ------------------------
# MUSIC SYSTEM
# ------------------------

ytdl_opts = {
    "format": "bestaudio",
    "quiet": True
}

ffmpeg_opts = {
    "options": "-vn"
}

ytdl = yt_dlp.YoutubeDL(ytdl_opts)


def get_audio(url):
    info = ytdl.extract_info(url, download=False)
    return info["url"], info["title"]


@bot.command()
async def join(ctx):
    if ctx.author.voice:
        await ctx.author.voice.channel.connect()


@bot.command()
async def leave(ctx):
    if ctx.voice_client:
        await ctx.voice_client.disconnect()


@bot.command()
async def play(ctx, url):
    if not ctx.voice_client:
        await ctx.invoke(bot.get_command("join"))

    audio, title = get_audio(url)

    ctx.voice_client.play(
        discord.FFmpegPCMAudio(audio, **ffmpeg_opts)
    )

    await ctx.send(f"🎵 Now playing: **{title}**")


# ------------------------
# ECONOMY SYSTEM
# ------------------------

def get_user(user_id):
    if user_id not in economy:
        economy[user_id] = {"coins": 0, "last_daily": 0}
    return economy[user_id]


@bot.command()
async def balance(ctx):
    user = get_user(str(ctx.author.id))
    await ctx.send(f"💰 You have {user['coins']} coins")


@bot.command()
async def daily(ctx):
    user = get_user(str(ctx.author.id))

    if user["last_daily"] + 86400 > int(discord.utils.utcnow().timestamp()):
        await ctx.send("⏳ Come back tomorrow!")
        return

    reward = random.randint(50, 150)
    user["coins"] += reward
    user["last_daily"] = int(discord.utils.utcnow().timestamp())

    save_data(ECO_FILE, economy)

    await ctx.send(f"🎁 You got {reward} coins!")


@bot.command()
async def gamble(ctx, amount: int):
    user = get_user(str(ctx.author.id))

    if user["coins"] < amount:
        await ctx.send("❌ Not enough coins")
        return

    if random.choice([True, False]):
        user["coins"] += amount
        await ctx.send("🎉 You won!")
    else:
        user["coins"] -= amount
        await ctx.send("💀 You lost!")

    save_data(ECO_FILE, economy)


# ------------------------
# LOGGING
# ------------------------

LOG_CHANNEL_NAME = "logs"


def get_log_channel(guild):
    for ch in guild.text_channels:
        if ch.name == LOG_CHANNEL_NAME:
            return ch
    return None


@bot.event
async def on_member_join(member):
    ch = get_log_channel(member.guild)
    if ch:
        await ch.send(f"✅ {member} joined")


@bot.event
async def on_member_remove(member):
    ch = get_log_channel(member.guild)
    if ch:
        await ch.send(f"❌ {member} left")


@bot.event
async def on_message_delete(message):
    if message.guild:
        ch = get_log_channel(message.guild)
        if ch:
            await ch.send(f"🗑 Deleted: {message.author}: {message.content}")


# ------------------------
# RUN BOT
# ------------------------

bot.run(TOKEN)
