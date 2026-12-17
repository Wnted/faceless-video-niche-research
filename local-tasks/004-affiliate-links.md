# Affiliate links (extra income from every video description)
Amazon Associates pays a commission on anything bought via the link (it needs 3 qualifying sales within 180 days or the account closes; that's fine to try).
1. Sign up at https://affiliate-program.amazon.com (Jacob's Amazon login; he answers tax/payment questions himself; website list: the YouTube channel URLs, e.g. https://www.youtube.com/@<quiz handle>, plus the Facts/Stoic channels if they exist). Ask Jacob before submitting.
2. With SiteStripe (bar at the top of amazon.com when logged in) make short links (amzn.to) for:
   - QUIZ: a popular trivia board game (e.g. "Trivial Pursuit") and a trivia question book.
   - FACTS: a best-selling fun facts book (e.g. "Uncle John's Bathroom Reader" or similar top seller).
   - MOTIVATION: "Meditations" by Marcus Aurelius (Gregory Hays translation) and "Letters from a Stoic" by Seneca.
3. Save each line as a repo variable (not secret), one line per product joined with \n:
   `gh variable set AFFILIATE_MOTIVATION -R Wnted/faceless-video-niche-research --body '📖 The book behind this channel: Meditations by Marcus Aurelius: <link>\n📖 Letters from a Stoic: <link>\n(As an Amazon Associate I earn from qualifying purchases.)'`
   Same for AFFILIATE_QUIZ (🎲 ...) and AFFILIATE_FACTS (📚 ...). Keep the disclosure line.
Result line: approved/pending, which variables are set.
