"""Extra demo data so dashboards, analytics and AI have enough to work with.

Only data lives here (no database code). run.py turns it into rows.
Two more organizations, 18 more volunteers, 11 more forms (ids 110-120) and
4 more groups. Applications for these are generated in run.py with a fixed
random seed, so every `--reset` creates exactly the same data.
"""

# (username, display name)
EXTRA_ORG_OWNERS = [
    ("bakureads", "Baku Reads"),
    ("caspiansports", "Caspian Youth Sports"),
]

EXTRA_ORGS = [
    {"name": "Baku Reads", "owner": "bakureads",
     "description": "Free reading clubs and English lessons for children in Baku libraries."},
    {"name": "Caspian Youth Sports", "owner": "caspiansports",
     "description": "Sports events and coaching for kids and teenagers around the Caspian."},
]

# (username, display name, city, interests, skills, bio)
EXTRA_VOLUNTEERS = [
    ("vol_nigar", "Nigar A.", "Baku", ["education", "children", "community"], ["teaching", "english"],
     "Pedagogy student who loves reading with kids."),
    ("vol_elvin", "Elvin R.", "Baku", ["sports", "outdoors", "environment"], ["first aid", "driving"],
     "Runs every morning on the boulevard."),
    ("vol_kamran", "Kamran H.", "Ganja", ["community", "food", "elderly"], ["cooking", "driving"], ""),
    ("vol_aysel", "Aysel M.", "Baku", ["animals", "environment"], ["photography", "social media"],
     "Takes photos of shelter animals so they find homes faster."),
    ("vol_rashad", "Rashad Q.", "Sumqayit", ["environment", "tech"], ["python", "design"], ""),
    ("vol_gunel", "Gunel S.", "Baku", ["education", "art", "children"], ["drawing", "english", "teaching"],
     "Art teacher on weekdays, volunteer on weekends."),
    ("vol_tural", "Tural B.", "Baku", ["sports", "children"], ["coaching", "first aid"], "Youth football coach."),
    ("vol_lamiya", "Lamiya N.", "Ganja", ["animals", "community"], ["veterinary", "english"],
     "Veterinary student."),
    ("vol_orkhan", "Orkhan F.", "Baku", ["environment", "outdoors"], ["driving", "photography"], ""),
    ("vol_sevinj", "Sevinj D.", "Baku", ["elderly", "community", "food"], ["cooking", "russian"],
     "Retired nurse, likes helping neighbours."),
    ("vol_farid", "Farid Y.", "Sumqayit", ["tech", "education"], ["python", "teaching"], ""),
    ("vol_narmin", "Narmin K.", "Baku", ["art", "community"], ["design", "social media"], ""),
    ("vol_ilkin", "Ilkin P.", "Ganja", ["sports", "outdoors"], ["first aid", "coaching"], ""),
    ("vol_zahra", "Zahra I.", "Baku", ["animals", "children"], ["english", "drawing"], ""),
    ("vol_emil", "Emil V.", "Baku", ["environment", "community"], ["driving", "english"], ""),
    ("vol_madina", "Madina J.", "Sumqayit", ["education", "elderly"], ["teaching", "russian"], ""),
    ("vol_ruslan", "Ruslan T.", "Baku", ["sports", "environment"], ["photography", "first aid"], ""),
    ("vol_shahla", "Shahla O.", "Ganja", ["food", "community"], ["cooking", "english"], ""),
]


def _q(qid, label, qtype, required=False, options=None):
    return {"id": qid, "label": label, "type": qtype, "required": required, "options": options or []}


# days = event date relative to today (negative = in the past)
EXTRA_FORMS = [
    {"id": 110, "org": "Green Baku", "title": "Plastic-Free Market Day", "status": "published", "days": 18,
     "location": "Taza Bazar, Baku", "capacity": 25, "tags": ["environment", "community"],
     "description": "Help shoppers switch to reusable bags and sort waste at the market.",
     "questions": [_q("shift", "Which shift suits you?", "single_choice", True, ["Morning", "Afternoon"]),
                   _q("role", "What would you like to do?", "single_choice", True,
                      ["Info stand", "Sorting waste", "Kids corner"]),
                   _q("why", "Why do you want to join?", "long_text")]},
    {"id": 111, "org": "Green Baku", "title": "Tree Care Saturday", "status": "published", "days": 25,
     "location": "Ganjlik park, Baku", "capacity": 40, "tags": ["environment", "outdoors"],
     "description": "Water and mulch the young trees we planted in spring.",
     "questions": [_q("gloves", "Can you bring your own gloves?", "yes_no"),
                   _q("hours", "How many hours can you stay?", "number", True),
                   _q("why", "Why do you want to join?", "long_text")]},
    {"id": 112, "org": "Paws Shelter", "title": "Cat Socialising Volunteers", "status": "published", "days": 9,
     "location": "Paws Shelter, Sumqayit", "capacity": 10, "tags": ["animals"],
     "description": "Spend time with shy cats so they get used to people before adoption.",
     "questions": [_q("days", "When can you come?", "multi_choice", True, ["Weekdays", "Saturday", "Sunday"]),
                   _q("allergy", "Are you allergic to cats?", "yes_no", True),
                   _q("exp", "Tell us about your experience with pets", "long_text")]},
    {"id": 113, "org": "Paws Shelter", "title": "Adoption Day Helpers", "status": "closed", "days": -12,
     "location": "Sumqayit seaside park", "capacity": 12, "tags": ["animals", "community"],
     "description": "Our autumn adoption day: welcome families and introduce our dogs.",
     "questions": [_q("role", "Preferred role", "single_choice", True, ["Welcome desk", "Dog handling", "Photos"]),
                   _q("exp", "Tell us about your experience with pets", "long_text")]},
    {"id": 114, "org": "Help Ganja", "title": "Winter Clothes Drive", "status": "published", "days": 14,
     "location": "Ganja city centre", "capacity": 30, "tags": ["community"],
     "description": "Collect, sort and deliver warm clothes to families before winter.",
     "questions": [_q("task", "Which task?", "single_choice", True, ["Collecting", "Sorting", "Delivering"]),
                   _q("car", "Can you bring a car?", "yes_no"),
                   _q("why", "Why do you want to join?", "long_text")]},
    {"id": 115, "org": "Help Ganja", "title": "Visiting Elderly Neighbours", "status": "published", "days": 7,
     "location": "Ganja", "capacity": 15, "tags": ["elderly", "community"],
     "description": "Visit lonely elderly neighbours for tea and a chat once a week.",
     "questions": [_q("lang", "Which languages do you speak?", "multi_choice", True,
                      ["Azerbaijani", "Russian", "English"]),
                   _q("freq", "How often can you visit?", "single_choice", True, ["Once", "Every week"]),
                   _q("why", "Why do you want to join?", "long_text")]},
    {"id": 116, "org": "Baku Reads", "title": "Weekend English Tutors", "status": "published", "days": 10,
     "location": "Central library, Baku", "capacity": 12, "tags": ["education", "children"],
     "description": "Teach simple English through stories and games on Saturdays.",
     "questions": [_q("level", "Which group would you like to teach?", "single_choice", True,
                      ["Beginner kids", "Teenagers", "Adults"]),
                   _q("hours", "Hours per week", "number", True),
                   _q("exp", "Your teaching experience", "long_text")]},
    {"id": 117, "org": "Baku Reads", "title": "Library Book Sorting", "status": "published", "days": 4,
     "location": "Children's library, Baku", "capacity": 20, "tags": ["education", "community"],
     "description": "Sort donated books by age and topic for our reading corners.",
     "questions": [_q("shift", "Which shift suits you?", "single_choice", True, ["Morning", "Afternoon"]),
                   _q("why", "Why do you want to join?", "long_text")]},
    {"id": 118, "org": "Baku Reads", "title": "Summer Reading Camp", "status": "draft", "days": 120,
     "location": "Baku", "capacity": 30, "tags": ["education", "children"],
     "description": "A two-week reading camp for children aged 8-12.",
     "questions": [_q("kids", "Have you worked with children?", "yes_no", True)]},
    {"id": 119, "org": "Caspian Youth Sports", "title": "Baku Fun Run Marshals", "status": "published", "days": 21,
     "location": "Baku boulevard", "capacity": 50, "tags": ["sports", "outdoors"],
     "description": "Guide runners, hand out water and cheer at our 5 km family fun run.",
     "questions": [_q("point", "Where would you like to help?", "single_choice", True,
                      ["Start/finish", "Water station", "Route marshal"]),
                   _q("firstaid", "Do you have first aid training?", "yes_no"),
                   _q("why", "Why do you want to join?", "long_text")]},
    {"id": 120, "org": "Caspian Youth Sports", "title": "Kids Football Coaching", "status": "closed", "days": -15,
     "location": "Neftchi stadium, Baku", "capacity": 8, "tags": ["sports", "children"],
     "description": "Assist our coaches at the autumn football school for kids.",
     "questions": [_q("exp", "Your coaching or sports experience", "long_text")]},
]

# How many applications each form gets (from the 18 extra volunteers)
EXTRA_APPLICATIONS = {106: 9, 107: 5, 109: 3, 110: 8, 111: 11, 112: 6, 113: 9, 114: 10, 115: 7,
                      116: 9, 117: 6, 119: 14, 120: 7}

# Short anonymous answers used for the "Why do you want to join?" style questions
WHY_ANSWERS = [
    "I want to help my city and meet new people who care about the same things.",
    "I have free time on weekends and want to do something useful for the community.",
    "Volunteering helps me practise teamwork and I love being outside.",
    "My friends joined last year and said it was a great experience.",
    "I care about the environment and want to keep Baku clean for everyone.",
    "I want to gain experience for my studies and give back to the community.",
    "I enjoy working with children and want to share what I know.",
    "I like animals and want to help them find a family.",
]

EXTRA_GROUPS = [
    {"org": "Baku Reads", "name": "Book Buddies", "tags": ["education", "children"],
     "description": "Volunteers who read with kids and share book ideas."},
    {"org": "Caspian Youth Sports", "name": "Run Club Baku", "tags": ["sports", "outdoors"],
     "description": "Weekly group runs and training tips for event marshals."},
    {"org": "Help Ganja", "name": "Ganja Helpers", "tags": ["community", "food"],
     "description": "Neighbours organising food boxes, clothes drives and visits."},
    {"org": "Green Baku", "name": "Zero Waste Baku", "tags": ["environment"],
     "description": "Tips for living with less plastic and planning market days."},
]

GROUP_CHATS = {
    "Book Buddies": ["Which books worked best with the 8-year-olds last week?",
                     "The picture dictionaries were a hit!", "I can bring more books on Saturday."],
    "Run Club Baku": ["Group run on Sunday at 8:00 near the flag square.", "Count me in!"],
    "Ganja Helpers": ["We still need two drivers for Friday's deliveries.", "I can drive, see you at 10."],
    "Zero Waste Baku": ["Bring your own cup to the market day, we will have a refill station."],
}
