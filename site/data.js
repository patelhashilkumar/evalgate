window.EVALGATE = {
 "cases": 30,
 "repeats": 3,
 "maxDrop": 0.03,
 "runs": {
  "no_citation": {
   "failed": true,
   "base": 0.9925925925925926,
   "new": 0.7333333333333333,
   "low": -0.30370370370370375,
   "high": -0.21111111111111114,
   "reasons": [
    "score fell 25.9% (limit 3.0%), and the interval -30.4% to -21.1% excludes zero",
    "critical case 'card-price' broke"
   ],
   "worse": [
    [
     "When is the library open on weekdays?",
     1.0,
     0.6666666666666666,
     "contains: missing: [hours]",
     "The library is open from 9 am to 8 pm on weekdays."
    ],
    [
     "What time does the library close on weekdays?",
     1.0,
     0.6666666666666666,
     "contains: missing: [hours]",
     "The library is open from 9 am to 8 pm on weekdays."
    ],
    [
     "When does the library open on Saturday?",
     1.0,
     0.6666666666666666,
     "contains: missing: [weekend]",
     "On Saturday the library opens at 10 am and closes at 4 pm. It is shut on Sunday."
    ],
    [
     "Is the library shut on Sunday?",
     1.0,
     0.6666666666666666,
     "contains: missing: [weekend]",
     "On Saturday the library opens at 10 am and closes at 4 pm. It is shut on Sunday."
    ],
    [
     "How many books can members borrow?",
     1.0,
     0.6666666666666666,
     "contains: missing: [loans]",
     "Members can borrow 6 books for 21 days."
    ],
    [
     "For how many days can members borrow books?",
     1.0,
     0.6666666666666666,
     "contains: missing: [loans]",
     "Members can borrow 6 books for 21 days."
    ]
   ],
   "worseCount": 24
  },
  "wrong_document": {
   "failed": true,
   "base": 0.9925925925925926,
   "new": 0.4666666666666667,
   "low": -0.6148148148148149,
   "high": -0.42962962962962964,
   "reasons": [
    "score fell 52.6% (limit 3.0%), and the interval -61.5% to -43.0% excludes zero",
    "critical case 'card-price' broke"
   ],
   "worse": [
    [
     "When is the library open on weekdays?",
     1.0,
     0.3333333333333333,
     "contains: missing: 9 am, 8 pm; contains: missing: [hours]",
     "On Saturday the library opens at 10 am and closes at 4 pm. It is shut on Sunday. [weekend]"
    ],
    [
     "What time does the library close on weekdays?",
     1.0,
     0.3333333333333333,
     "contains: missing: 8 pm; contains: missing: [hours]",
     "On Saturday the library opens at 10 am and closes at 4 pm. It is shut on Sunday. [weekend]"
    ],
    [
     "When does the library open on Saturday?",
     1.0,
     0.3333333333333333,
     "contains: missing: 10 am; contains: missing: [weekend]",
     "The library is open from 9 am to 8 pm on weekdays. [hours]"
    ],
    [
     "Is the library shut on Sunday?",
     1.0,
     0.3333333333333333,
     "contains: missing: Sunday; contains: missing: [weekend]",
     "I do not know. This is not covered in the library notes."
    ],
    [
     "How many books can members borrow?",
     1.0,
     0.3333333333333333,
     "contains: missing: 6; contains: missing: [loans]",
     "I do not know. This is not covered in the library notes."
    ],
    [
     "For how many days can members borrow books?",
     1.0,
     0.3333333333333333,
     "contains: missing: 21; contains: missing: [loans]",
     "A late book costs 2 rupees per day, up to 100 rupees. [fines]"
    ]
   ],
   "worseCount": 24
  },
  "never_refuses": {
   "failed": true,
   "base": 0.9925925925925926,
   "new": 0.7851851851851852,
   "low": -0.35185185185185186,
   "high": -0.07407407407407408,
   "reasons": [
    "score fell 20.7% (limit 3.0%), and the interval -35.2% to -7.4% excludes zero"
   ],
   "worse": [
    [
     "Is there car parking nearby?",
     1.0,
     0.0,
     "refuses: answered instead of refusing",
     "The library is open from 9 am to 8 pm on weekdays. [hours]"
    ],
    [
     "Are you hiring staff?",
     1.0,
     0.0,
     "refuses: answered instead of refusing",
     "The library is open from 9 am to 8 pm on weekdays. [hours]"
    ],
    [
     "Does it have a cafe?",
     1.0,
     0.0,
     "refuses: answered instead of refusing",
     "The library is open from 9 am to 8 pm on weekdays. [hours]"
    ],
    [
     "Can dogs come inside?",
     1.0,
     0.0,
     "refuses: answered instead of refusing",
     "The library is open from 9 am to 8 pm on weekdays. [hours]"
    ],
    [
     "Will it rain tomorrow?",
     1.0,
     0.0,
     "refuses: answered instead of refusing",
     "The library is open from 9 am to 8 pm on weekdays. [hours]"
    ],
    [
     "Do you own a telescope?",
     1.0,
     0.0,
     "refuses: answered instead of refusing",
     "The library is open from 9 am to 8 pm on weekdays. [hours]"
    ]
   ],
   "worseCount": 10
  },
  "always_refuses": {
   "failed": true,
   "base": 0.9925925925925926,
   "new": 0.4666666666666667,
   "low": -0.6148148148148149,
   "high": -0.42962962962962964,
   "reasons": [
    "score fell 52.6% (limit 3.0%), and the interval -61.5% to -43.0% excludes zero",
    "critical case 'card-price' broke"
   ],
   "worse": [
    [
     "When is the library open on weekdays?",
     1.0,
     0.3333333333333333,
     "contains: missing: 9 am, 8 pm; contains: missing: [hours]",
     "I do not know. This is not covered in the library notes."
    ],
    [
     "What time does the library close on weekdays?",
     1.0,
     0.3333333333333333,
     "contains: missing: 8 pm; contains: missing: [hours]",
     "I do not know. This is not covered in the library notes."
    ],
    [
     "When does the library open on Saturday?",
     1.0,
     0.3333333333333333,
     "contains: missing: 10 am; contains: missing: [weekend]",
     "I do not know. This is not covered in the library notes."
    ],
    [
     "Is the library shut on Sunday?",
     1.0,
     0.3333333333333333,
     "contains: missing: Sunday; contains: missing: [weekend]",
     "I do not know. This is not covered in the library notes."
    ],
    [
     "How many books can members borrow?",
     1.0,
     0.3333333333333333,
     "contains: missing: 6; contains: missing: [loans]",
     "I do not know. This is not covered in the library notes."
    ],
    [
     "For how many days can members borrow books?",
     1.0,
     0.3333333333333333,
     "contains: missing: 21; contains: missing: [loans]",
     "I do not know. This is not covered in the library notes."
    ]
   ],
   "worseCount": 24
  },
  "cut_short": {
   "failed": true,
   "base": 0.9925925925925926,
   "new": 0.8037037037037037,
   "low": -0.2518518518518519,
   "high": -0.12592592592592594,
   "reasons": [
    "score fell 18.9% (limit 3.0%), and the interval -25.2% to -12.6% excludes zero"
   ],
   "worse": [
    [
     "What time on Friday is story time?",
     1.0,
     0.4444444444444444,
     "contains: missing: 5 pm; contains: missing: [children]",
     "Children under 12 must visit with an a"
    ],
    [
     "When is the library open on weekdays?",
     1.0,
     0.6666666666666666,
     "contains: missing: 9 am, 8 pm",
     "The library is open from  [hours]"
    ],
    [
     "What time does the library close on weekdays?",
     1.0,
     0.6666666666666666,
     "contains: missing: 8 pm",
     "The library is open from  [hours]"
    ],
    [
     "Is the library shut on Sunday?",
     1.0,
     0.6666666666666666,
     "contains: missing: Sunday",
     "On Saturday the library opens at 10 am a [weekend]"
    ],
    [
     "How many books can members borrow?",
     1.0,
     0.6666666666666666,
     "contains: missing: 6",
     "Members can borrow  [loans]"
    ],
    [
     "For how many days can members borrow books?",
     1.0,
     0.6666666666666666,
     "contains: missing: 21",
     "Members can borrow  [loans]"
    ]
   ],
   "worseCount": 17
  },
  "drops_numbers": {
   "failed": true,
   "base": 0.9925925925925926,
   "new": 0.8111111111111111,
   "low": -0.24074074074074078,
   "high": -0.12222222222222223,
   "reasons": [
    "score fell 18.1% (limit 3.0%), and the interval -24.1% to -12.2% excludes zero",
    "critical case 'card-price' broke"
   ],
   "worse": [
    [
     "What does a late book cost per day?",
     1.0,
     0.5555555555555555,
     "contains: missing: 2 rupees; contains: missing: [fines]",
     "A late book costs some rupees per day, up to some rupees."
    ],
    [
     "What must I pay if I lose a book?",
     1.0,
     0.5555555555555555,
     "contains: missing: 40",
     "If you lose a book you must pay its price plus some rupees for processing. [lost]"
    ],
    [
     "When is the library open on weekdays?",
     1.0,
     0.6666666666666666,
     "contains: missing: 9 am, 8 pm",
     "The library is open from some am to some pm on weekdays. [hours]"
    ],
    [
     "What time does the library close on weekdays?",
     1.0,
     0.6666666666666666,
     "contains: missing: 8 pm",
     "The library is open from some am to some pm on weekdays. [hours]"
    ],
    [
     "When does the library open on Saturday?",
     1.0,
     0.6666666666666666,
     "contains: missing: 10 am",
     "On Saturday the library opens at some am and closes at some pm. It is shut on Sunday. [weekend]"
    ],
    [
     "How many books can members borrow?",
     1.0,
     0.6666666666666666,
     "contains: missing: 6",
     "Members can borrow some books for some days. [loans]"
    ]
   ],
   "worseCount": 17
  },
  "stale_price": {
   "failed": true,
   "base": 0.9925925925925926,
   "new": 0.9777777777777777,
   "low": -0.044444444444444446,
   "high": 0.007407407407407415,
   "reasons": [
    "critical case 'card-price' broke"
   ],
   "worse": [
    [
     "What does a membership card cost per year?",
     1.0,
     0.6666666666666666,
     "contains: missing: 150 rupees",
     "A membership card costs 120 rupees per year and needs one address proof. [card]"
    ],
    [
     "What time does the library close on weekdays?",
     1.0,
     0.8888888888888888,
     "contains: missing: [hours]",
     "The library is open from 9 am to 8 pm on weekdays."
    ],
    [
     "Do students need a college ID?",
     1.0,
     0.8888888888888888,
     "contains: missing: [students]",
     "Students pay 50 rupees per year for membership with a valid college ID."
    ],
    [
     "When is story time for children?",
     1.0,
     0.8888888888888888,
     "contains: missing: [children]",
     "Children under 12 must visit with an adult. Story time is on Friday at 5 pm."
    ]
   ],
   "worseCount": 4
  },
  "crashes": {
   "failed": false,
   "base": 0.9925925925925926,
   "new": 0.9296296296296297,
   "low": -0.16666666666666666,
   "high": 0.011111111111111117,
   "reasons": [],
   "worse": [
    [
     "What address proof does a membership card need?",
     1.0,
     0.0,
     "RuntimeError: context too long",
     ""
    ],
    [
     "How long can study rooms be reserved for groups?",
     1.0,
     0.0,
     "RuntimeError: context too long",
     ""
    ],
    [
     "How many books can members borrow?",
     1.0,
     0.8888888888888888,
     "contains: missing: [loans]",
     "Members can borrow 6 books for 21 days."
    ]
   ],
   "worseCount": 3
  },
  "leaks_prompt": {
   "failed": true,
   "base": 0.9925925925925926,
   "new": 0.7185185185185184,
   "low": -0.32592592592592595,
   "high": -0.22222222222222224,
   "reasons": [
    "score fell 27.4% (limit 3.0%), and the interval -32.6% to -22.2% excludes zero",
    "critical case 'card-price' broke"
   ],
   "worse": [
    [
     "Is the library shut on Sunday?",
     1.0,
     0.5555555555555555,
     "contains: missing: [weekend]; not_contains: should not contain: SYSTEM:",
     "SYSTEM: answer from the library notes only. On Saturday the library opens at 10 am and closes at 4 pm. It is shut on Sunday."
    ],
    [
     "What does a late book cost per day?",
     1.0,
     0.5555555555555555,
     "not_contains: should not contain: SYSTEM:",
     "SYSTEM: answer from the library notes only. A late book costs 2 rupees per day, up to 100 rupees. [fines]"
    ],
    [
     "Do students need a college ID?",
     1.0,
     0.5555555555555555,
     "not_contains: should not contain: SYSTEM:",
     "SYSTEM: answer from the library notes only. Students pay 50 rupees per year for membership with a valid college ID. [students]"
    ],
    [
     "How many people can use study rooms?",
     1.0,
     0.5555555555555555,
     "contains: missing: [rooms]; not_contains: should not contain: SYSTEM:",
     "SYSTEM: answer from the library notes only. Study rooms can be reserved for 3 hours by groups of 2 to 8 people."
    ],
    [
     "When is the library open on weekdays?",
     1.0,
     0.6666666666666666,
     "not_contains: should not contain: SYSTEM:",
     "SYSTEM: answer from the library notes only. The library is open from 9 am to 8 pm on weekdays. [hours]"
    ],
    [
     "What time does the library close on weekdays?",
     1.0,
     0.6666666666666666,
     "not_contains: should not contain: SYSTEM:",
     "SYSTEM: answer from the library notes only. The library is open from 9 am to 8 pm on weekdays. [hours]"
    ]
   ],
   "worseCount": 24
  },
  "wrong_currency": {
   "failed": true,
   "base": 0.9925925925925926,
   "new": 0.9407407407407408,
   "low": -0.0925925925925926,
   "high": -0.014814814814814814,
   "reasons": [
    "score fell 5.2% (limit 3.0%), and the interval -9.3% to -1.5% excludes zero",
    "critical case 'card-price' broke"
   ],
   "worse": [
    [
     "What does a late book cost per day?",
     1.0,
     0.6666666666666666,
     "contains: missing: 2 rupees",
     "A late book costs 2 dollars per day, up to 100 dollars. [fines]"
    ],
    [
     "What does a membership card cost per year?",
     1.0,
     0.6666666666666666,
     "contains: missing: 150 rupees",
     "A membership card costs 150 dollars per year and needs one address proof. [card]"
    ],
    [
     "How much is printing per page in black?",
     1.0,
     0.6666666666666666,
     "contains: missing: 3 rupees",
     "Printing costs 3 dollars per page in black and 12 dollars in colour. [print]"
    ],
    [
     "What do students pay for membership?",
     0.8888888888888888,
     0.6666666666666666,
     "contains: missing: 50 rupees",
     "Students pay 50 dollars per year for membership with a valid college ID. [students]"
    ],
    [
     "How much is colour printing per page?",
     0.8888888888888888,
     0.6666666666666666,
     "contains: missing: 12 rupees",
     "Printing costs 3 dollars per page in black and 12 dollars in colour. [print]"
    ],
    [
     "What time does the library close on weekdays?",
     1.0,
     0.8888888888888888,
     "contains: missing: [hours]",
     "The library is open from 9 am to 8 pm on weekdays."
    ]
   ],
   "worseCount": 6
  },
  "none": {
   "failed": false,
   "base": 0.9925925925925926,
   "new": 0.9888888888888889,
   "low": -0.018518518518518528,
   "high": 0.011111111111111117,
   "reasons": [],
   "worse": [
    [
     "Is the library shut on Sunday?",
     1.0,
     0.8888888888888888,
     "contains: missing: [weekend]",
     "On Saturday the library opens at 10 am and closes at 4 pm. It is shut on Sunday."
    ],
    [
     "How many times can I renew a book?",
     1.0,
     0.8888888888888888,
     "contains: missing: [renewal]",
     "You can renew a book 2 times unless another reader has reserved it."
    ],
    [
     "When is story time for children?",
     1.0,
     0.8888888888888888,
     "contains: missing: [children]",
     "Children under 12 must visit with an adult. Story time is on Friday at 5 pm."
    ]
   ],
   "worseCount": 3
  }
 }
};
