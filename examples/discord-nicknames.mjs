// A Discord bot that checks nicknames when members join or change them, and asks moderators
// to look at the ambiguous ones instead of acting on its own.
// npm install discord.js slurguard
// Not on npm yet: from a clone, build the data once (python3 tools/build_data.py) and import
// from '../js/src/index.mjs' instead of 'slurguard'.
import { Client, GatewayIntentBits, Events } from 'discord.js';
import { createGuard } from 'slurguard';

const guard = createGuard({ preset: 'standard' });
const MOD_CHANNEL = process.env.MOD_CHANNEL_ID;
const client = new Client({ intents: [GatewayIntentBits.Guilds, GatewayIntentBits.GuildMembers] });

async function review(member) {
  const name = member.nickname ?? member.user.displayName;
  const { verdict, matches } = guard.check(name);
  if (verdict === 'allow') return;
  const channel = await client.channels.fetch(MOD_CHANNEL);
  if (verdict === 'refuse') {
    await member.setNickname(`member-${member.id.slice(-4)}`, 'name refused by slurguard');
    await channel.send(`Renamed <@${member.id}> (${matches.map((m) => m.category).join(', ')}).`);
  } else {
    await channel.send(`Please look at the name of <@${member.id}>: held by slurguard, not changed.`);
  }
}

client.on(Events.GuildMemberAdd, review);
client.on(Events.GuildMemberUpdate, (_, member) => review(member));
client.login(process.env.DISCORD_TOKEN);
