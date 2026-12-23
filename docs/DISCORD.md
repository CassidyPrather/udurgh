# The Discord channel

So that people without GitHub can ask for things: a post in one channel becomes a pull request with its text and
files in `Inbox/`, within the hour. The bot answers with the link and puts a rabbit on the post.

Everything posted there becomes public, with the poster's display name. Say so in the channel's topic, and make the
channel for this alone.

To set it up, once:

1. On the [Discord developer page](https://discord.com/developers/applications): **New Application**, then **Bot**.
   Turn on **Message Content Intent**. Copy the token.
2. **OAuth2 > URL Generator**: scope **bot**; permissions **View Channels**, **Read Message History**,
   **Send Messages**, **Add Reactions**. Open the address it gives and add the bot to the server. Let it see only that channel.
3. In this repository, **Settings > Secrets and variables > Actions**: a secret `DISCORD_TOKEN` with the token, and a
   variable `DISCORD_CHANNEL` with the channel's id (right-click it in Discord with developer mode on, **Copy Channel ID**).
4. **Settings > Actions > General**: allow GitHub Actions to create pull requests.
5. **Actions > Discord > Run workflow** to try it.

It takes models, pictures, sounds and text up to 25 MB each. It takes no archives and no `.blend`: both can hold
anything.
