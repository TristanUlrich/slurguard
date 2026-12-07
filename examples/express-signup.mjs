// Refuse a hateful username at sign-up, hold an ambiguous one for a moderator.
// npm install express slurguard
// Not on npm yet: from a clone, build the data once (python3 tools/build_data.py) and import
// from '../js/src/index.mjs' instead of 'slurguard'.
import express from 'express';
import { createGuard } from 'slurguard';

// maxLength: your field's real limit; no input can then cost more. Rate-limit sign-ups as usual.
const guard = createGuard({ preset: 'standard', locale: 'en', reserved: true, protect: ['YourBrand'], maxLength: 64 });
const app = express();
app.use(express.json());

app.post('/signup', (req, res) => {
  if (typeof req.body.username !== 'string') return res.status(400).json({ error: 'A username is needed.' });
  const result = guard.check(req.body.username);
  const { verdict, code, matches } = result;
  if (verdict === 'refuse') {
    // the code and the ids go to your logs; the person only learns that the name is not available
    // (saying which word or which category was caught teaches how to get around it)
    console.info('signup refused', code, matches.map((m) => m.id));
    return res.status(422).json({ error: guard.message(result, 'en') });
  }
  const account = { username: req.body.username, needsReview: verdict === 'review' };
  // ...save the account; if needsReview, put it in your moderation queue
  res.status(201).json(account);
});

app.listen(3000);
