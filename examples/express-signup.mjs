// Refuse a hateful username at sign-up, hold an ambiguous one for a moderator.
// npm install express slurguard
import express from 'express';
import { createGuard } from 'slurguard';

// maxLength: your field's real limit; no input can then cost more. Rate-limit sign-ups as usual.
const guard = createGuard({ preset: 'standard', locale: 'en', reserved: true, protect: ['YourBrand'], maxLength: 64 });
const app = express();
app.use(express.json());

app.post('/signup', (req, res) => {
  const { verdict, matches } = guard.check(req.body.username ?? '');
  if (verdict === 'refuse') {
    // never repeat the word back: the ids are enough for your logs
    return res.status(422).json({ error: 'This username is not available.', reason: matches.map((m) => m.category) });
  }
  const account = { username: req.body.username, needsReview: verdict === 'review' };
  // ...save the account; if needsReview, put it in your moderation queue
  res.status(201).json(account);
});

app.listen(3000);
