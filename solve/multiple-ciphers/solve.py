#!/usr/bin/env python3
"""
Multiple_Ciphers -- solver.

Usage (handout path as the only argument; flag goes to stdout):

    python3 solve.py ciphertext.txt

The cipher is a repeating-key Vigenere whose key stream advances over ASCII
letters only: case is preserved, and spaces, digits, "_", braces and non-ASCII
letters (the "e" with a grave accent in "Vigenere") are never enciphered and
never consume a key letter.  Period comes from the index of coincidence, each
column is broken as a Caesar with a chi-square test against English letter
frequencies, and a small word-list descent repairs the noisiest column.
Everything except the flag is written to stderr.
"""
import hashlib
import re
import sys
from collections import Counter

ENGLISH = [8.17, 1.49, 2.78, 4.25, 12.70, 2.23, 2.02, 6.09, 6.97, 0.15, 0.77,
           4.03, 2.41, 6.75, 7.51, 1.93, 0.10, 5.99, 6.33, 9.06, 2.76, 0.98,
           2.36, 0.15, 1.97, 0.07]

# ~1000 most common English words plus a few crypto terms, used only by the
# clean-up pass that fixes the last noisy key column.
WORDS = set("""
    a ability able about above absolutely accept access accident according account accounts across act
    acting action actions active activities activity actual actually ad add added addition additional
    address administration adult advanced advantage advice afraid africa african after afternoon again
    against age agency agent ago agree agreed agreement ahead aid air airport al album alive all allow
    allowed almost alone along alphabetic already also alternative although always am amazing america
    american americans among amount an analysis and angeles animal animals announced annual another
    answer anti any anymore anyone anything anyway anywhere apart app apparently appear appeared appears
    apple application apply appreciate approach april are area areas arm arms army around arrived art
    article articles artist arts as ask asked asking ass assistant associated association at attack
    attempt attention audience august australia australian author authority available average avoid
    award awards aware away awesome b baby back background bad bag balance ball band bank bar base based
    basic basis battle bay be beach bear beat beautiful beauty became because become becomes becoming
    bed been beer before began begin beginning behind being believe believed below benefit benefits best
    bet better between beyond big bigger biggest bill billion birth birthday bit bitch black block blog
    blood blue board boat body book books border born boss both bottom bought box boy boys brain brand
    break breaking bridge bring bringing britain british broke broken brother brought brown budget build
    building built bus business busy but buy buying by c caesar california call called calling calls
    came camera camp campaign can canada canadian cancer cannot capacity capital captain car card cards
    care career carried carry cars case cases cash cast cat catch caught cause caused cell cells cent
    center central centre centuries century certain certainly chairman challenge chance change changed
    changes changing channel character characters charge charles cheap check chicago chief child
    children china chinese choice choose chris christ christian christmas church cipher ciphers
    ciphertext cities citizens city civil claim claims class classes classic clean clear clearly click
    climate close closed closer clothes club co coach coast code coffee cold collection college color
    come comes coming command comment comments commercial commission committee common communities
    community companies company compared competition complete completed completely complex computer
    concept concerned condition conditions conference congress connection consider considered
    construction contact content continue continued continues contract control conversation cool copy
    core corner correct cost costs could council count countries country county couple course court
    cover covered crazy create created credit crew crime criminal critical cross crowd cryptanalysis
    cultural culture cup current currently customers cut d dad daily damage damn dance dangerous dark
    data date dating daughter david day days de dead deal dear death december decide decided decision
    decisions deep defense definitely degree demand democratic department described description design
    designed despite details develop developed development dick did die died difference different
    difficult digital dinner direct direction directly director discovered discussion disease distance
    district division do doctor does dog dogs doing dollars done dont door double doubt down dr draw
    dream dress drink drinking drive driver driving drop dropped drug drugs dry dude due during duty e
    each earlier early earth easier easily east eastern easy eat eating economic economy ed edge edition
    education effect effective effects effort efforts eight either election electric elements else
    emergency employees encrypt encrypted encrypting encryption end ended ends enemy energy engine
    engineering england english enjoy enough ensure enter entered entire entirely environment
    environmental episode equipment especially established estate etc europe european even evening event
    events eventually ever every everybody everyone everything evidence evil ex exactly example
    excellent except exchange excited executive exist existing expect expected experience explain extra
    extremely eye eyes f face facebook fact facts failed failure fair faith fall families family famous
    fan fans fantastic far farm fashion fast fat father favorite fear feature features february federal
    feel feeling feelings feels feet fell fellow felt female festival few field fifth fight fighting
    figure figures file filled film final finally financial find finding fine finish finished fire firm
    first fish fit five fix fixed flag flat flight floor florida fly flying focus follow followed
    following follows food foot football for force forced forces foreign forest forever forget form
    former forms forward found foundation four fourth france frank free freedom french fresh friday
    friend friends from front fuck fucking fuel full fully fun function fund funds funny further future
    g gain game games garden gas gave gay general generally generation george german germany get gets
    getting gift girl girls give given gives giving glad glass global go goal goals god goes going gold
    gone gonna good google got gotta government governor grade grand great greater greatest green ground
    group groups grow growing growth guard guess guide gun guy guys h had hair half hall hand handle
    hands happen happened happening happens happy hard harry has hate have having he head health healthy
    hear heard hearing heart heat heavy held hell hello help helped helping helps henry her here herself
    hey hi high higher highest highly hill him himself his history hit hold holding holy home honest
    hope horse hospital host hot hotel hour hours house houses housing how however http huge human
    hundred hurt husband i ice idea ideas if ii ill image images imagine immediately impact important
    impossible improve in inc include included includes including income increase increased indeed
    independent india indian individual individuals industrial industry influence information initial
    injury inside instead institute insurance intelligence intended interest interested interesting
    international internet interview interwoven into introduced introduction investigation investment
    involved iron is island israel issue issued issues it items its itself j jack james january japan
    japanese jesus job jobs joe john johnson join joined joint jones journal judge july june just
    justice k keep keeping kept key keyword kick kid kids kill killed killing kind king knew know
    knowing knowledge known knows l la labor labour lack lady lake land language large larger largest
    last late later latest law laws lead leader leaders leadership leading league learn learned learning
    least leave leaves leaving led lee left legal length less let letter letters level levels library
    lie lies life light like liked likely likes limit limited line lines link links list listen
    literally little live lived lives living local located location lol london long longer look looked
    looking looks lord los lose losing loss lost lot lots louis love loved lovely low lower luck lucky m
    machine mad made magazine magic mail main major majority make makes making male man managed
    management manager many map march mark market marketing marriage married martin mary mass massive
    master match material materials matter matters may maybe me mean meaning means meant media medical
    medicine meet meeting member members memory men mental mention mentioned message met metal method
    mexico michael mid middle might mike miles military million mind mine minister minute minutes miss
    missed missing mission mix mobile model models modern mom moment monday money month months moon more
    morning most mostly mother mountain mouth move moved movement movie movies moving mr mrs much
    multiple murder museum music must my myself n name named names nation national nations natural
    nature near nearly necessary need needed needs negative neither net network never new news next nice
    night nine no nobody non none nor normal north northern not note notes nothing notice november now
    nuclear number numbers o obama obviously ocean october of off offer offered offers office officer
    officers official often oh oil ok okay old older on once one ones online only onto open opened
    opening operating operation operations opinion opportunity option options or order ordered orders
    organization original other others otherwise our out outside over overall own owned owner p page
    paid pain pair paper parents paris park parliament part particular particularly parties partner
    parts party pass passed past path patient patients paul pay paying peace people per percent perfect
    performance perhaps period person personal peter phone photo photos physical pick picked picture
    pictures piece pieces place placed places plaintext plan plane planning plans plant plants play
    played player players playing plays please plenty plus point points police policies policy political
    politics polyalphabetic poor pop popular population port position positive possible possibly post
    posted potential power powerful powers practice pre prepared presence present presented president
    press pressure pretty prevent previous previously price prices primary prime prince prior prison
    private pro probably problem problems process produce produced product production products
    professional professor profile profit program programs progress project projects promise proper
    property proposed protect protection proud prove provide provided provides providing public
    published pull purchase purpose push put putting quality quarter queen question questions quick
    quickly quite r race radio rain raise raised ran range rare rate rates rather re reach reached
    reaction read reading ready real reality realize really reason reasons receive received recent
    recently record records red reduce reference regarded region regional regular related relationship
    release released religion religious remain remained remains remember remove removed repeating report
    reported reports request require required research resistant resources respect response
    responsibility responsible rest result results return returned review rich richard ride right rights
    ring rise risk river road robert rock role roll room rose round royal rule rules run running runs
    russia russian s sad safe safety said sale sales same san saturday save saw say saying says scale
    scene school schools science score scott screen sea search season seat second seconds secret
    secretary section security see seeing seem seemed seems seen self sell selling senate send senior
    sense sent separate september series serious seriously serve served service services session set
    setting seven several sex sexual shall shape share she ship shit shoot shooting shop short shot
    should show showed showing shown shows shut sick side sides sign signed significant signs silver
    similar simple simply since single sir sister sit site sites sitting situation six size skills skin
    sky sleep slightly slow small smaller smart smith so social society software sold solid solution
    some somebody someone something sometimes somewhere son song songs soon sorry sort soul sound sounds
    source sources south southern space spanish speak speaking special species specific speech speed
    spend spending spent spirit sport sports spot spread spring square st staff stage stand standard
    standards standing star stars start started starting starts state stated statement states station
    status stay steel step steps steve stick still stock stone stop stopped store stories story straight
    strategy street strength stress strong structure student students studies study stuff stupid style
    subject substituting substitution success successful such suggest summer sun sunday super supply
    support supporting supposed sure surface surprise sweet system systems t table take taken takes
    taking talk talking target taste tax tea teacher teachers teaching team teams technical technology
    television tell telling tells ten term terms terrible test texas text than thank thanks that the
    their them themselves then theory there therefore these they thing things think thinking thinks
    third this thomas those though thought thoughts thousands three through throughout throw thus till
    time times tired title to today together told tom tomorrow tonight too took top total totally touch
    tough tour toward towards town track trade traditional traffic train training transfer travel treat
    treated treatment tree trial trick tricks tried trip trouble true truly trump trust truth try trying
    turn turned turning turns tv twice twitter two type types u uk under understand understanding union
    unique unit united units university unless until up upon upper us usa use used useful users uses
    using usually v valley value van variety various vehicle version very via vice victory video videos
    view views vigenere village violence visit voice volume vote vs w wait waiting wake walk walking
    wall wanna want wanted wants war warm was washington waste watch watched watching water way ways we
    weapons wear wearing weather web website wedding week weekend weeks weight weird welcome well went
    were west western what whatever when where whether which while white who whole whom whose why wide
    widely wife wild will william willing win wind window windows wine winner winning winter wish with
    within without woman women won wonder wonderful wood word words work worked workers working works
    world worry worse worst worth would wow write writing written wrong wrote x y yeah year years yes
    yesterday yet york you young your yours yourself youth zone
""".split())


def as_ints(key):
    return [ord(c) - 97 if isinstance(c, str) else int(c) for c in key]


def decrypt(ct, key):
    """Vigenere-decrypt; the key index advances on ASCII letters only."""
    k, out, i = as_ints(key), [], 0
    for ch in ct:
        if ch.isascii() and ch.isalpha():
            base = ord("A") if ch.isupper() else ord("a")
            out.append(chr((ord(ch) - base - k[i % len(k)]) % 26 + base))
            i += 1
        else:
            out.append(ch)
    return "".join(out)


def ic(seq):
    c = Counter(seq)
    n = len(seq)
    return sum(v * (v - 1) for v in c.values()) / (n * (n - 1)) if n > 1 else 0.0


def chi_square_key(letters, period):
    """Per column, pick the Caesar shift whose result best fits English frequencies."""
    key = []
    for i in range(period):
        col = letters[i::period]
        n, best, best_chi = len(col), 0, float("inf")
        for shift in range(26):
            cnt = Counter((ord(c) - 97 - shift) % 26 for c in col)
            chi = sum((cnt[j] - n * p / 100.0) ** 2 / (n * p / 100.0)
                      for j, p in enumerate(ENGLISH))
            if chi < best_chi:
                best, best_chi = shift, chi
        key.append(best)
    return key


def word_stats(ct, key):
    ws = re.findall(r"[A-Za-z]+", decrypt(ct, key).lower())
    known = sum(1 for w in ws if w in WORDS)
    return known / float(len(ws)), known, len(ws)


def clean_up(ct, key):
    """Coordinate descent maximising the share of dictionary words in the plaintext."""
    key = as_ints(key)
    best = word_stats(ct, key)[0]
    improved = True
    while improved:
        improved = False
        for i in range(len(key)):
            for shift in range(26):
                if shift == key[i]:
                    continue
                trial = key[:]
                trial[i] = shift
                ratio = word_stats(ct, trial)[0]
                if ratio > best:
                    best, key, improved = ratio, trial, True
    return key


def main(argv):
    if len(argv) != 2:
        print("usage: python3 solve.py ciphertext.txt", file=sys.stderr)
        return 2
    path = argv[1]
    raw = open(path, "rb").read()
    ct = raw.decode("utf-8")
    letters = [c.lower() for c in ct if c.isascii() and c.isalpha()]
    print("[i] file          : %s (%d bytes)" % (path, len(raw)), file=sys.stderr)
    print("[i] sha256        : %s" % hashlib.sha256(raw).hexdigest(), file=sys.stderr)
    print("[i] ascii letters : %d, overall IC %.4f" % (len(letters), ic(letters)), file=sys.stderr)

    scores = {L: sum(ic("".join(letters[i::L])) for i in range(L)) / L
              for L in range(1, 31)}
    ranked = sorted(scores, key=lambda L: -scores[L])
    print("[i] best periods  : " + ", ".join("%d:%.3f" % (L, scores[L]) for L in ranked[:6]),
          file=sys.stderr)

    best = None
    for period in sorted({ranked[0], 2 * ranked[0]}):
        key = clean_up(ct, chi_square_key(letters, period))
        ratio, known, total = word_stats(ct, key)
        print("[i] period %-2d     : key %-20s dictionary words %2d/%2d"
              % (period, "".join(chr(97 + s) for s in key), known, total), file=sys.stderr)
        if best is None or ratio > best[0]:
            best = (ratio, "".join(chr(97 + s) for s in key))

    key_str = best[1]
    plain = decrypt(ct, key_str)
    print("[i] key stream    : %s (period %d)" % (key_str, len(key_str)), file=sys.stderr)
    print("[i] plaintext     : %d chars, sha256 %s"
          % (len(plain), hashlib.sha256(plain.encode()).hexdigest()), file=sys.stderr)
    for line in plain.splitlines():
        print("[i]   " + line, file=sys.stderr)

    flag = re.search(r"[A-Za-z0-9_]+\{[^}]+\}", plain).group(0)
    print(flag)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
