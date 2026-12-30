-- ============================================================================
-- Migration 0002: Seed Speaking Practice Prompts from source.html (10 Topics)
-- Idempotent: safe to re-run (uses ON CONFLICT (slug) DO UPDATE).
-- ============================================================================

INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-01-part1-q01', 'Topic 01: Health & Daily Habits (Sức Khỏe & Thói Quen Hằng Ngày)', 'fa-heart-pulse', 'part1', 1, 'Tell me about your neighborhood.', 'I live in a peaceful neighborhood in the city. It is very convenient because there are many shops, supermarkets, and coffee shops near my house. Also, my neighbors are really friendly and helpful.', '["peaceful (yên bình)", "friendly neighbors (hàng xóm thân thiện)", "convenient (tiện lợi)", "shops and cafes"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-01-part1-q02', 'Topic 01: Health & Daily Habits (Sức Khỏe & Thói Quen Hằng Ngày)', 'fa-heart-pulse', 'part1', 2, 'Do you often make a list?', 'Yes, I often make a to-do list on my phone every morning. It helps me remember important tasks and manage my time better. When I go to the supermarket, I also write a shopping list so I don''t buy unnecessary things.', '["to-do list (danh sách việc cần làm)", "shopping list", "forget things (quên đồ)", "save time"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-01-part1-q03', 'Topic 01: Health & Daily Habits (Sức Khỏe & Thói Quen Hằng Ngày)', 'fa-heart-pulse', 'part1', 3, 'Do you think museums are important?', 'Yes, I think museums are very important. They help young people learn about the history and culture of their country. Without museums, we might forget important events from the past.', '["learn about history (học về lịch sử)", "culture (văn hóa)", "preserve (bảo tồn)", "interesting"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-01-part2-cue', 'Topic 01: Health & Daily Habits (Sức Khỏe & Thói Quen Hằng Ngày)', 'fa-heart-pulse', 'part2', 1, 'Describe an article about health you read online', 'I would like to talk about an interesting article about health that I read online last week. It was about the bad effects of staying up late and how to get better sleep. I found this article on a popular health website while I was surfing the Internet before going to bed. From the article, I learned many useful facts. For example, it said that using smartphones before sleeping can make our brains tired and cause insomnia. It also gave some simple advice, such as drinking warm water and turning off electronic devices 30 minutes before sleeping. I think this is a very good article because the information is clear and easy to understand. Moreover, the advice is practical and comes from real doctors. After reading it, I became more aware of my health and started going to bed earlier.', '{"bullets": ["What the article was", "When and where you read it", "What you learned from it", "And explain why you think it is a good or bad article"], "outline": [{"label": "What", "text": "An article about healthy eating / sleep / insomnia (mất ngủ) / staying up late."}, {"label": "When & Where", "text": "Last week / a few days ago, on a popular health website while browsing before bed."}, {"label": "What you learned", "text": "Using phones before sleep causes insomnia; drink warm water & turn off devices 30 mins early."}, {"label": "Good or bad", "text": "Very good and practical -> makes me more aware of my health and change my daily habits."}]}'::jsonb, 'intermediate', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-01-part3-q01', 'Topic 01: Health & Daily Habits (Sức Khỏe & Thói Quen Hằng Ngày)', 'fa-heart-pulse', 'part3', 1, 'What is the distinction between information on TV and information in magazines?', 'The main difference is how people receive the information. TV uses moving pictures and sound, so it is more lively and easy to watch. In contrast, magazines only have text and photos, so people need more time to read them.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-01-part3-q02', 'Topic 01: Health & Daily Habits (Sức Khỏe & Thói Quen Hằng Ngày)', 'fa-heart-pulse', 'part3', 2, 'Do people still purchase magazines in your own country?', 'Yes, some people still buy magazines, especially older people or fashion lovers. However, the number is much smaller than in the past because most people read news online for free now.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-01-part3-q03', 'Topic 01: Health & Daily Habits (Sức Khỏe & Thói Quen Hằng Ngày)', 'fa-heart-pulse', 'part3', 3, 'Do you feel the people now are healthier than people in the past?', 'Yes and no. Today, people have better hospitals and medicine, so they can cure many diseases. However, modern life is very stressful, and many people eat too much fast food and do less exercise than people in the past.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-02-part1-q01', 'Topic 02: Wildlife & Nature (Thế Giới Động Vật & Thiên Nhiên)', 'fa-paw', 'part1', 1, 'Do you live in a house or in an apartment?', 'Currently, I live in a small apartment in the city. I have lived here for about two years with my close friend. It is not very big, but it is clean, comfortable, and close to my school.', '["bedsit (phòng trọ khép kín)", "apartment", "house", "clean and comfortable"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-02-part1-q02', 'Topic 02: Wildlife & Nature (Thế Giới Động Vật & Thiên Nhiên)', 'fa-paw', 'part1', 2, 'Do you often go to the library?', 'No, not really, because I am a bit lazy to go to the library and it is quite far from my house. Instead, I usually go to a quiet coffee shop near my home to study or read books.', '["far from home", "prefer coffee shop / cafe", "study or read books"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-02-part1-q03', 'Topic 02: Wildlife & Nature (Thế Giới Động Vật & Thiên Nhiên)', 'fa-paw', 'part1', 3, 'What kinds of birthday gifts do you like to receive?', 'I really like receiving perfume on my birthday. It is a practical gift that I can use in my daily life. Whenever I wear nice perfume, I feel much more confident when going out with my friends.', '["perfume (nước hoa)", "practical gift", "feel more confident"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-02-part2-cue', 'Topic 02: Wildlife & Nature (Thế Giới Động Vật & Thiên Nhiên)', 'fa-paw', 'part2', 1, 'Describe a time when you saw an interesting bird/animal', 'I would like to talk about an interesting animal that I saw last year, which is an alpaca. I saw it when I visited a wildlife park in Da Lat with my family during our summer holiday. At first sight, the alpaca looked very cute and funny. It had a long neck, big dark eyes, and very thick, soft white fur. It was about the size of a small horse, and it only ate grass and vegetables. When we walked near it, the alpaca was not shy at all. In fact, it came close to us to ask for food and even looked at the camera when we took pictures. I found this animal really interesting because its face always looked like it was smiling. Seeing it was a wonderful experience and helped me relax after a busy time at school.', '{"bullets": ["What it looks like", "When did you see it?", "Where do you see it?", "And explain why you found it interesting?"], "outline": [{"label": "What animal", "text": "Alpaca (lạc đà không bướu) / Sphynx cat / Owl / Peacock."}, {"label": "When & Where", "text": "Last summer / last year, at a wildlife park in Da Lat with my family."}, {"label": "Appearance", "text": "Medium size, thick soft white fur, long neck, big dark eyes, eats grass."}, {"label": "Why interesting", "text": "Very friendly, funny smiling face, loves taking photos with visitors."}]}'::jsonb, 'intermediate', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-02-part3-q01', 'Topic 02: Wildlife & Nature (Thế Giới Động Vật & Thiên Nhiên)', 'fa-paw', 'part3', 1, 'Why do people keep pets?', 'People keep pets mainly for companionship. Pets like dogs and cats can give emotional support, reduce stress, and help people feel less lonely after a hard day at work.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-02-part3-q02', 'Topic 02: Wildlife & Nature (Thế Giới Động Vật & Thiên Nhiên)', 'fa-paw', 'part3', 2, 'Do people in your country keep exotic pets?', 'Yes, some young people in my country keep exotic pets like snakes, lizards, or hedgehogs. They think these animals look unique and cool, although they are quite expensive to take care of.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-02-part3-q03', 'Topic 02: Wildlife & Nature (Thế Giới Động Vật & Thiên Nhiên)', 'fa-paw', 'part3', 3, 'What is the purpose of having zoos?', 'Zoos help protect endangered animals from extinction by giving them a safe place to live and food to eat. Besides, zoos are good places for children to learn about wildlife in real life.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-02-part3-q04', 'Topic 02: Wildlife & Nature (Thế Giới Động Vật & Thiên Nhiên)', 'fa-paw', 'part3', 4, 'Why do some people refuse to eat meat?', 'Some people stop eating meat because they love animals and think it is wrong to kill them for food. Others become vegetarians for health reasons, because eating too much meat can cause heart disease.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-02-part3-q05', 'Topic 02: Wildlife & Nature (Thế Giới Động Vật & Thiên Nhiên)', 'fa-paw', 'part3', 5, 'Do you think people do not respect animals these days?', 'I think people respect animals more than before. Nowadays, there are many laws to protect wildlife, and more people treat their pets like family members.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-03-part1-q01', 'Topic 03: Work & Career (Công Việc & Định Hướng Nghề Nghiệp)', 'fa-briefcase', 'part1', 1, 'What do you like about your studies?', 'What I like most about my studies is that my major is very practical for my future career. It helps me understand more about global issues and society. Also, I hope this degree will help me get a good job with a high salary after graduation.', '["practical for future career", "high salaries", "global issues and society"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-03-part1-q02', 'Topic 03: Work & Career (Công Việc & Định Hướng Nghề Nghiệp)', 'fa-briefcase', 'part1', 2, 'What do you do to help you concentrate?', 'To concentrate better, I usually sit in a quiet place like my bedroom or a quiet cafe. I also put on my headphones to block out noise and turn off notifications on my phone so I don''t get distracted.', '["quiet place", "use headphones", "turn off phone notifications"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-03-part1-q03', 'Topic 03: Work & Career (Công Việc & Định Hướng Nghề Nghiệp)', 'fa-briefcase', 'part1', 3, 'How do people often celebrate birthdays in your country?', 'In my country, people usually celebrate their birthdays with family and close friends. They often go to a restaurant or have a small party at home with delicious food, a birthday cake, and gifts.', '["family and close friends", "restaurant", "birthday cake and gifts"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-03-part2-cue', 'Topic 03: Work & Career (Công Việc & Định Hướng Nghề Nghiệp)', 'fa-briefcase', 'part2', 1, 'Describe a job that you dislike', 'I would like to describe a job that I would never want to do, which is working as an accountant. I know a lot about this job because my older sister is an accountant at a big company. Every day, she has to sit in front of a computer for eight hours and work with thousands of numbers. I don''t want to do this job because it is very repetitive and boring. Moreover, it requires 100% accuracy, because even a small mistake with money can cause big problems for the company. At the end of each month, she often has to work overtime, which makes her extremely stressed. The job market is also very competitive, so it is hard to find a secure position. Personally, I am a creative person and I like talking to people, so I feel that being an accountant is totally not for me.', '{"bullets": ["What is the job", "Why you don’t want to do it", "How you feel about the job"], "outline": [{"label": "What job", "text": "Accountant (kế toán) – learned about it from my older sister."}, {"label": "Why not", "text": "Work with thousands of numbers -> repetitive; requires 100% accuracy; overtime stress."}, {"label": "Job market", "text": "Very competitive job market, hard to find a secure position."}, {"label": "How you feel", "text": "Boring, high-pressure, not suitable for a creative and sociable person like me."}]}'::jsonb, 'intermediate', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-03-part3-q01', 'Topic 03: Work & Career (Công Việc & Định Hướng Nghề Nghiệp)', 'fa-briefcase', 'part3', 1, 'What kind of jobs are boring?', 'I think jobs with repetitive tasks are very boring, such as working in a factory or entering data into a computer all day. These jobs don''t need much creativity, and sometimes they are also low-paid with high pressure.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-03-part3-q02', 'Topic 03: Work & Career (Công Việc & Định Hướng Nghề Nghiệp)', 'fa-briefcase', 'part3', 2, 'Why do some people stay in boring jobs?', 'Many people stay in boring jobs because they want stability and a safe monthly salary. Also, some workers do not have enough qualifications or confidence to change to a new career.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-03-part3-q03', 'Topic 03: Work & Career (Công Việc & Định Hướng Nghề Nghiệp)', 'fa-briefcase', 'part3', 3, 'What can people do to stop feeling bored?', 'When people feel bored, they should try something new outside of work. For example, they can travel to new places, go to the gym, or hang out with their friends on the weekend.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-03-part3-q04', 'Topic 03: Work & Career (Công Việc & Định Hướng Nghề Nghiệp)', 'fa-briefcase', 'part3', 4, 'Can robots replace human workers?', 'No, I don''t think robots can completely replace humans. Robots are good at doing repetitive work in factories, but they cannot do jobs that need creativity, feelings, and communication like teachers or doctors.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-04-part1-q01', 'Topic 04: Weather & Travel (Thời Tiết & Những Chuyến Đi)', 'fa-plane-departure', 'part1', 1, 'How has your hometown changed over the past 10 years?', 'My hometown has changed a lot over the past 10 years. It has become much more modern with many new shopping malls, tall buildings, and wider roads. However, there is also more traffic and air pollution now.', '["more modern", "tall buildings", "wider roads", "more traffic and air pollution"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-04-part1-q02', 'Topic 04: Weather & Travel (Thời Tiết & Những Chuyến Đi)', 'fa-plane-departure', 'part1', 2, 'Are there many museums in your hometown?', 'Actually, there are not many museums in my hometown, only two or three small ones. The most famous one is the local history museum, where students sometimes go on school trips.', '["not many", "local history museum", "school trips"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-04-part1-q03', 'Topic 04: Weather & Travel (Thời Tiết & Những Chuyến Đi)', 'fa-plane-departure', 'part1', 3, 'Do you often use dictionaries?', 'Yes, I use an online dictionary almost every day when I study English. It is very fast and convenient for checking the meaning and pronunciation of new words.', '["online dictionary", "fast and convenient", "meaning and pronunciation"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-04-part2-cue', 'Topic 04: Weather & Travel (Thời Tiết & Những Chuyến Đi)', 'fa-plane-departure', 'part2', 1, 'Describe a trip that has been delayed by the weather', 'I would like to talk about a trip to Da Nang that was delayed because of bad weather last summer. This trip was very important to me because it was a family vacation to celebrate the end of my school year. We had booked the flight tickets and hotel a month in advance, so everyone was very excited. However, on the day of our flight, there was a big storm with heavy rain and strong winds. Because it was unsafe to fly, the airline announced that our flight was delayed for five hours. We had to sit at the airport and wait for a long time. At first, I felt really disappointed and tired because we lost half a day of our holiday. To pass the time, my family drank coffee and talked together at the airport. After this experience, I learned that we should always check the weather forecast carefully before going on a trip.', '{"bullets": ["When it was", "Why it was important", "How it was delayed", "And explain how you felt about it"], "outline": [{"label": "When", "text": "Last summer."}, {"label": "Why important", "text": "A family vacation to Da Nang to celebrate the end of my school year."}, {"label": "How delayed", "text": "Big storm with heavy rain and strong winds -> flight delayed for 5 hours at the airport."}, {"label": "How you felt", "text": "Disappointed and tired at first -> drank coffee and talked -> learned to check weather forecast."}]}'::jsonb, 'intermediate', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-04-part3-q01', 'Topic 04: Weather & Travel (Thời Tiết & Những Chuyến Đi)', 'fa-plane-departure', 'part3', 1, 'How does weather affect people in your country?', 'Weather affects people''s daily lives a lot in Vietnam. During the rainy season, heavy rain often causes flooding and terrible traffic jams, while in summer, the hot weather makes people feel tired when working outside.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-04-part3-q02', 'Topic 04: Weather & Travel (Thời Tiết & Những Chuyến Đi)', 'fa-plane-departure', 'part3', 2, 'Do you think that the weather affects people''s mood?', 'Yes, definitely. On bright, sunny days, people usually feel happier and more energetic to go out. On the other hand, dark and rainy days often make people feel sad, lazy, and sleepy.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-04-part3-q03', 'Topic 04: Weather & Travel (Thời Tiết & Những Chuyến Đi)', 'fa-plane-departure', 'part3', 3, 'Does air pollution affect the weather?', 'Yes, I think so. Air pollution traps heat in the atmosphere, which makes the weather hotter and causes climate change and extreme storms.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-04-part3-q04', 'Topic 04: Weather & Travel (Thời Tiết & Những Chuyến Đi)', 'fa-plane-departure', 'part3', 4, 'Do you think there is anything that we can do to prevent bad weather?', 'We cannot control the weather completely, but we can reduce bad weather in the future by protecting the environment. For example, people can plant more trees, use public transport, and save electricity.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-05-part1-q01', 'Topic 05: History & Heritage (Lịch Sử & Di Sản Văn Hóa)', 'fa-landmark', 'part1', 1, 'Do you often go on a picnic now?', 'Not very often because I am quite busy with my studies during the week. However, when I have free time on weekends, I like going on a picnic in the park with my friends to relax and enjoy the fresh air.', '["busy with studies", "weekends", "park", "relax and enjoy fresh air"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-05-part1-q02', 'Topic 05: History & Heritage (Lịch Sử & Di Sản Văn Hóa)', 'fa-landmark', 'part1', 2, 'Would you like to change anything about your home? Why?', 'Yes, I would like to repaint my bedroom walls in a brighter color and add some small green plants. That would make my room look fresher, more modern, and more comfortable for studying.', '["repaint walls", "brighter color", "green plants", "fresher and more comfortable"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-05-part1-q03', 'Topic 05: History & Heritage (Lịch Sử & Di Sản Văn Hóa)', 'fa-landmark', 'part1', 3, 'Did you like ice-cream when you were younger?', 'Yes, I loved ice cream when I was a child, just like most kids. My favorite flavors were chocolate and strawberry, and I always asked my parents to buy it for me on hot summer days.', '["loved it", "chocolate and strawberry", "hot summer days"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-05-part2-cue', 'Topic 05: History & Heritage (Lịch Sử & Di Sản Văn Hóa)', 'fa-landmark', 'part2', 1, 'Describe an interesting historical event', 'I would like to talk about a very famous historical event in Vietnam, which is the Battle of Dien Bien Phu. This important event took place in 1954 in Dien Bien Phu, a valley in the northwest of Vietnam. I first learned about this battle when I was in high school during my history lessons, and I also watched some documentaries about it on TV. At that time, the Vietnamese army, led by General Vo Nguyen Giap, fought bravely against the strong French army. Even though the French had modern weapons, Vietnamese soldiers used smart strategies and received great support from local people. After 56 days of fighting, Vietnam finally won the battle. This victory was a crucial milestone because it ended French control in Vietnam. I find this event very interesting and meaningful because it shows the strong spirit and patriotism of Vietnamese people. It always makes me feel proud of my country''s history.', '{"bullets": ["When the event took place", "How you learnt about this era", "What happened", "And explain why you find it interesting"], "outline": [{"label": "What & When", "text": "The Battle of Dien Bien Phu, took place in 1954 in northwest Vietnam."}, {"label": "How you learnt", "text": "High school history lessons and TV documentaries."}, {"label": "What happened", "text": "Vietnamese army led by General Vo Nguyen Giap defeated the French army after 56 days."}, {"label": "Why interesting", "text": "Crucial milestone, shows bravery, smart strategies, and patriotism -> feel proud."}]}'::jsonb, 'intermediate', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-05-part3-q01', 'Topic 05: History & Heritage (Lịch Sử & Di Sản Văn Hóa)', 'fa-landmark', 'part3', 1, 'What do you think we can learn by studying events of the past?', 'By studying history, we can learn valuable lessons from past mistakes so we don''t repeat them. It also helps us understand our culture and appreciate the peaceful life we have today.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-05-part3-q02', 'Topic 05: History & Heritage (Lịch Sử & Di Sản Văn Hóa)', 'fa-landmark', 'part3', 2, 'Do you think an area can benefit from having an interesting historic place locally? In what way?', 'Yes, definitely. A famous historic place can attract many tourists, which brings more money and creates jobs for local people. It also makes local residents feel proud of their hometown.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-05-part3-q03', 'Topic 05: History & Heritage (Lịch Sử & Di Sản Văn Hóa)', 'fa-landmark', 'part3', 3, 'Are there other ways people can learn about history, apart from at school?', 'Yes, people can learn about history in many fun ways outside school. For example, they can visit museums, watch historical movies, read books, or watch videos on YouTube.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-05-part3-q04', 'Topic 05: History & Heritage (Lịch Sử & Di Sản Văn Hóa)', 'fa-landmark', 'part3', 4, 'How do people in your country feel about protecting historic buildings?', 'Most Vietnamese people believe it is very important to protect historic buildings because they are part of our national heritage. Both the government and local communities try to repair and keep these old places clean for visitors.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-06-part1-q01', 'Topic 06: Rules & Lifestyle (Quy Định & Lối Sống Hằng Ngày)', 'fa-scale-balanced', 'part1', 1, 'Do you go running a lot?', 'I don''t run every day, but I go running about two or three times a week in the park near my house. It is a simple and great way for me to stay healthy and relax after studying.', '["2–3 times a week", "park near my house", "stay healthy and relax"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-06-part1-q02', 'Topic 06: Rules & Lifestyle (Quy Định & Lối Sống Hằng Ngày)', 'fa-scale-balanced', 'part1', 2, 'What is the farthest distance you’ve traveled by car?', 'The farthest distance I have traveled by car was about 300 kilometers when my family went on a trip to the beach last summer. The journey took around five hours, and I really enjoyed looking at the beautiful mountain views outside the window.', '["about 300 kilometers", "family trip to the beach", "five hours", "mountain views"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-06-part1-q03', 'Topic 06: Rules & Lifestyle (Quy Định & Lối Sống Hằng Ngày)', 'fa-scale-balanced', 'part1', 3, 'Do you like studying geography at school?', 'Yes, I quite liked studying geography at school. It helped me learn about different countries, rivers, and weather around the world, which is very useful when I travel.', '["quite liked it", "different countries, rivers, and weather", "useful when traveling"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-06-part2-cue', 'Topic 06: Rules & Lifestyle (Quy Định & Lối Sống Hằng Ngày)', 'fa-scale-balanced', 'part2', 1, 'Describe a rule you dislike', 'I would like to talk about a school rule that I really disliked when I was in high school. The rule was that students were completely banned from bringing or using mobile phones at school. The school teachers believed that phones would distract students from their lessons. However, most of my classmates and I thought this rule was too strict and inconvenient. I actually violated this rule once when I brought my phone to class to message my mother about picking me up after school. Unfortunately, my teacher saw it and took my phone away until the end of the day. The main reason I disliked this rule was that students sometimes needed their phones in emergencies or to look up new words in English class. Instead of banning phones completely, I think the school should have allowed students to use them during break time.', '{"bullets": ["What it was", "How others thought about this rule", "Have you ever violated this rule", "Explain why you did not like this rule"], "outline": [{"label": "What rule", "text": "Students were completely banned from bringing or using mobile phones at high school."}, {"label": "Others'' view", "text": "Teachers thought phones distract students; classmates felt it was too strict & inconvenient."}, {"label": "Violated?", "text": "Yes, once texted my mom about picking me up -> teacher saw and took it until end of day."}, {"label": "Why disliked", "text": "Needed phones in emergencies or to look up English words -> should allow during break time."}]}'::jsonb, 'intermediate', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-06-part3-q01', 'Topic 06: Rules & Lifestyle (Quy Định & Lối Sống Hằng Ngày)', 'fa-scale-balanced', 'part3', 1, 'Why is it important to obey law?', 'Obeying the law is important because it keeps society safe, fair, and peaceful. Without laws, there would be chaos and crime, and people''s rights would not be protected.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-06-part3-q02', 'Topic 06: Rules & Lifestyle (Quy Định & Lối Sống Hằng Ngày)', 'fa-scale-balanced', 'part3', 2, 'What can parents and teachers do to help children follow the rules?', 'First, parents and teachers should set a good example because children often copy adults. Second, instead of just punishing them, adults should explain why the rules are important to keep them safe.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-06-part3-q03', 'Topic 06: Rules & Lifestyle (Quy Định & Lối Sống Hằng Ngày)', 'fa-scale-balanced', 'part3', 3, 'Apart from rules, what other things are necessary in a school to shape positive habits in a child?', 'Besides rules, schools need a friendly environment where teachers encourage and respect students. Also, outdoor activities and teamwork projects help children learn responsibility and good communication skills.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-07-part1-q01', 'Topic 07: Language & Learning (Ngôn Ngữ & Phương Pháp Học Tập)', 'fa-book-open', 'part1', 1, 'Do you like to travel alone or in a group?', 'I prefer traveling in a group with my friends or family rather than going alone. Traveling together is much more fun because we can talk, share delicious food, and help each other take nice photos.', '["in a group", "friends or family", "share delicious food", "take nice photos"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-07-part1-q02', 'Topic 07: Language & Learning (Ngôn Ngữ & Phương Pháp Học Tập)', 'fa-book-open', 'part1', 2, 'When you visit new places, what do you like to do?', 'When I visit a new place, the first thing I love to do is try the local street food. I also enjoy visiting famous tourist attractions and taking lots of photos to keep memories.', '["local street food", "famous tourist attractions", "take lots of photos"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-07-part1-q03', 'Topic 07: Language & Learning (Ngôn Ngữ & Phương Pháp Học Tập)', 'fa-book-open', 'part1', 3, 'How often did you attend or have parties when you were a child?', 'When I was a child, I attended parties a few times a year, mostly birthday parties of my classmates and cousins. I always looked forward to them because we could eat lots of sweets and play fun games together.', '["a few times a year", "birthday parties", "eat lots of sweets and play fun games"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-07-part2-cue', 'Topic 07: Language & Learning (Ngôn Ngữ & Phương Pháp Học Tập)', 'fa-book-open', 'part2', 1, 'Describe a time you learn a difficult word', 'I would like to talk about a difficult English word that I learned recently, which is ''entrepreneur''. It means a person who starts their own business. I first came across this word two months ago while I was reading an online article about successful business people for my English class. At first, I had no idea what it meant, so I looked it up in the Cambridge online dictionary to read its definition and Vietnamese translation. I found this word really hard to learn for two reasons. First, it has a very strange spelling with many letters, so I kept writing it wrong. Second, its pronunciation was tricky for me because it comes from French and has many syllables. To remember it, I listened to the dictionary audio many times and wrote the word ten times in my notebook. Now, I can use it confidently when speaking and writing.', '{"bullets": ["What this word is", "Where you read it for the first time", "How you find the meaning for the word", "And explain why you found it difficult to learn"], "outline": [{"label": "What word", "text": "''Entrepreneur'' (người khởi nghiệp / doanh nhân)."}, {"label": "Where first read", "text": "In an online article about successful business people two months ago."}, {"label": "How found meaning", "text": "Looked it up in the Cambridge online dictionary & listened to pronunciation audio."}, {"label": "Why difficult", "text": "Strange spelling with many letters & tricky French pronunciation -> wrote it 10 times."}]}'::jsonb, 'intermediate', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-07-part3-q01', 'Topic 07: Language & Learning (Ngôn Ngữ & Phương Pháp Học Tập)', 'fa-book-open', 'part3', 1, 'Do you think learning songs and poems are a waste of time?', 'No, I don''t think it is a waste of time at all. Learning songs and poems helps students improve their memory, learn new vocabulary naturally, and understand more about culture and literature.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-07-part3-q02', 'Topic 07: Language & Learning (Ngôn Ngữ & Phương Pháp Học Tập)', 'fa-book-open', 'part3', 2, 'How practical is it for young students to learn facts about the world? (e.g., dates in history)', 'Knowing basic facts about history and the world is useful because it gives students general knowledge. However, instead of just memorizing boring dates, teachers should explain why those events are important to our life today.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-07-part3-q03', 'Topic 07: Language & Learning (Ngôn Ngữ & Phương Pháp Học Tập)', 'fa-book-open', 'part3', 3, 'Are there any new techniques that schoolchildren can use to remember new information more easily?', 'Yes, nowadays students can use mind maps, colorful flashcards, or educational apps like Quizlet on their phones. Watching short videos on YouTube also makes learning much more fun and easier to remember.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-08-part1-q01', 'Topic 08: Childhood & Memories (Tuổi Thơ & Kỷ Niệm Đáng Nhớ)', 'fa-gift', 'part1', 1, 'Have you ever got lost?', 'Yes, I got lost once when I traveled to a big city last year and my phone battery died. Fortunately, I asked a friendly local shop owner for directions, and she helped me find my way back to the hotel.', '["once in a big city", "phone battery died", "asked a friendly local shop owner"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-08-part1-q02', 'Topic 08: Childhood & Memories (Tuổi Thơ & Kỷ Niệm Đáng Nhớ)', 'fa-gift', 'part1', 2, 'Can you read a map when you get lost?', 'Yes, I am quite good at reading maps, especially Google Maps on my smartphone. I usually look for big buildings or street names around me to find the right direction.', '["Google Maps on smartphone", "big buildings or street names", "right direction"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-08-part1-q03', 'Topic 08: Childhood & Memories (Tuổi Thơ & Kỷ Niệm Đáng Nhớ)', 'fa-gift', 'part1', 3, 'Are there a lot of holidays in your country?', 'Yes, there are quite a few public holidays in Vietnam, such as Tet holiday, National Day, and Reunification Day. During these holidays, people usually have time to rest, visit their families, or travel together.', '["Tet holiday, National Day", "time to rest", "visit families or travel together"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-08-part2-cue', 'Topic 08: Childhood & Memories (Tuổi Thơ & Kỷ Niệm Đáng Nhớ)', 'fa-gift', 'part2', 1, 'Describe a special toy you have in your childhood', 'I would like to describe a very special toy from my childhood, which was a brown teddy bear. It was a birthday gift from my parents when I turned seven years old. I still remember how excited I was when I opened the big gift box and saw it inside. The teddy bear was medium-sized, about 40 centimeters tall, and it had very soft brown fur. It was made of soft fabric and cotton, so it was super comfortable to hug, and it also wore a cute red ribbon around its neck. This toy was very special to me because it was like my best friend during my childhood. Whenever my parents were busy at work, I talked to it and played with it in my room. I even hugged it to sleep every night because it made me feel safe. Although I am older now, I still keep that teddy bear carefully on my bookshelf.', '{"bullets": ["What it was", "Who gave it to you", "What it looked like", "And explain why it was a special toy for you"], "outline": [{"label": "What toy", "text": "A brown teddy bear."}, {"label": "Who gave", "text": "A birthday gift from my parents when I turned seven years old."}, {"label": "Appearance", "text": "Medium-sized (40 cm), soft brown fur, made of fabric and cotton, cute red ribbon."}, {"label": "Why special", "text": "Like a best friend, hugged it to sleep every night, made me feel safe."}]}'::jsonb, 'intermediate', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-08-part3-q01', 'Topic 08: Childhood & Memories (Tuổi Thơ & Kỷ Niệm Đáng Nhớ)', 'fa-gift', 'part3', 1, 'Are there any changes in children’s toys over time?', 'Yes, toys have changed a lot. In the past, children played with simple toys made of wood, paper, or plastic like dolls and toy cars, whereas today many kids prefer electronic toys, video games, and smartphones.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-08-part3-q02', 'Topic 08: Childhood & Memories (Tuổi Thơ & Kỷ Niệm Đáng Nhớ)', 'fa-gift', 'part3', 2, 'What are the benefits of playing with toys?', 'Playing with toys helps children develop their imagination and creativity. Moreover, when kids share toys and play together, they learn important social skills like teamwork and communication.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-08-part3-q03', 'Topic 08: Childhood & Memories (Tuổi Thơ & Kỷ Niệm Đáng Nhớ)', 'fa-gift', 'part3', 3, 'What criteria are important when parents choose toys for their kids?', 'First, parents should make sure the toys are safe and made from non-toxic materials. Second, they should choose educational toys that match the child''s age and help them learn new skills.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-08-part3-q04', 'Topic 08: Childhood & Memories (Tuổi Thơ & Kỷ Niệm Đáng Nhớ)', 'fa-gift', 'part3', 4, 'Is there peer pressure about toys among children?', 'Yes, I think there is. When children see their friends at school having new or expensive toys, they often feel jealous and ask their parents to buy the same ones so they don''t feel left out.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-09-part1-q01', 'Topic 09: Games & Brain Teasers (Trò Chơi Trí Tuệ & Giải Đố)', 'fa-puzzle-piece', 'part1', 1, 'Do you often go on a picnic now?', 'Not very often because I am quite busy with my studies during the week. However, when I have free time on weekends, I like going on a picnic in the park with my friends to relax and enjoy the fresh air.', '["busy with studies", "weekends", "park", "relax and enjoy fresh air"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-09-part1-q02', 'Topic 09: Games & Brain Teasers (Trò Chơi Trí Tuệ & Giải Đố)', 'fa-puzzle-piece', 'part1', 2, 'Would you like to change anything about your home? Why?', 'Yes, I would like to repaint my bedroom walls in a brighter color and add some small green plants. That would make my room look fresher, more modern, and more comfortable for studying.', '["repaint bedroom walls", "brighter color", "green plants", "comfortable for studying"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-09-part1-q03', 'Topic 09: Games & Brain Teasers (Trò Chơi Trí Tuệ & Giải Đố)', 'fa-puzzle-piece', 'part1', 3, 'What do you do to help you concentrate?', 'To concentrate better, I usually sit in a quiet place like my bedroom or a quiet cafe. I also put on my headphones to block out noise and turn off notifications on my phone so I don''t get distracted.', '["quiet place", "use headphones", "turn off notifications"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-09-part2-cue', 'Topic 09: Games & Brain Teasers (Trò Chơi Trí Tuệ & Giải Đố)', 'fa-puzzle-piece', 'part2', 1, 'Describe a puzzle you enjoy solving', 'I would like to talk about a puzzle that I really enjoy solving, which is the Rubik''s Cube. I first learned about this puzzle when I was in secondary school. One of my classmates brought a Rubik''s Cube to class and solved it in just one minute, which looked really cool to me. So I bought one and learned how to solve it from YouTube videos. The goal of this puzzle is to twist and turn the small colored squares until each of the six sides has only one color. To solve it, you need patience, good memory, and some simple step-by-step formulas. At first, it was quite confusing, but after practicing for a week, I could finally complete it. I like solving the Rubik''s Cube so much because it helps me relax and stay away from my phone screen. It is also a great brain exercise that improves my concentration and patience.', '{"bullets": ["What is the name of the puzzle", "How you came to know about it", "How this puzzle is solved", "And explain why you like this puzzle so much"], "outline": [{"label": "Name", "text": "Rubik''s Cube."}, {"label": "How you knew", "text": "Classmate solved it in 1 minute in secondary school -> learned from YouTube."}, {"label": "How solved", "text": "Twist and turn colored squares until each of the six sides has one color; needs step-by-step formulas."}, {"label": "Why you like it", "text": "Helps me relax, stay away from phone screen, great brain exercise for concentration."}]}'::jsonb, 'intermediate', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-09-part3-q01', 'Topic 09: Games & Brain Teasers (Trò Chơi Trí Tuệ & Giải Đố)', 'fa-puzzle-piece', 'part3', 1, 'Why do parents let their children play puzzles?', 'Parents let their children play puzzles because they are great for brain development. Puzzles help kids improve their memory, patience, and problem-solving skills while having fun.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-09-part3-q02', 'Topic 09: Games & Brain Teasers (Trò Chơi Trí Tuệ & Giải Đố)', 'fa-puzzle-piece', 'part3', 2, 'What kinds of puzzles improve people’s intelligence?', 'Logic puzzles like Sudoku or chess are very good for improving critical thinking and planning skills. Meanwhile, word puzzles like crosswords can help people learn more vocabulary and improve their language skills.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-09-part3-q03', 'Topic 09: Games & Brain Teasers (Trò Chơi Trí Tuệ & Giải Đố)', 'fa-puzzle-piece', 'part3', 3, 'Why are detective stories attractive to people?', 'Detective stories are exciting because they have mysteries and unexpected twists that make readers curious. People enjoy guessing who the criminal is before the detective reveals the answer.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-09-part3-q04', 'Topic 09: Games & Brain Teasers (Trò Chơi Trí Tuệ & Giải Đố)', 'fa-puzzle-piece', 'part3', 4, 'Which do you think is better? A detective movie or its original novel?', 'I think the original novel is usually better because it has more details and lets readers use their imagination. However, detective movies are also great if you want quick entertainment with exciting sound and visual effects.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-10-part1-q01', 'Topic 10: Customer Service & Shopping (Dịch Vụ Khách Hàng & Mua Sắm)', 'fa-headset', 'part1', 1, 'What kind of food do you like to eat for barbecue?', 'For a barbecue, I really love eating grilled beef, pork belly, and fresh seafood like shrimp and squid. I also like grilling vegetables such as mushrooms and corn because they taste sweet and delicious.', '["grilled beef, pork belly", "fresh seafood (shrimp and squid)", "mushrooms and corn"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-10-part1-q02', 'Topic 10: Customer Service & Shopping (Dịch Vụ Khách Hàng & Mua Sắm)', 'fa-headset', 'part1', 2, 'Would you like to have a barbecue with your family or your friends?', 'I enjoy having a barbecue with both, but I prefer doing it with my friends. When we gather around the grill, the atmosphere is very lively and relaxed, and we can cook, laugh, and chat for hours.', '["prefer with friends", "lively and relaxed atmosphere", "cook, laugh, and chat"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-10-part1-q03', 'Topic 10: Customer Service & Shopping (Dịch Vụ Khách Hàng & Mua Sắm)', 'fa-headset', 'part1', 3, 'Where do people in your country go for a picnic?', 'In Vietnam, people usually go to large public parks, lakesides, or green camping areas just outside the city for a picnic. These places have fresh air, lots of trees, and plenty of space for children to play.', '["large public parks, lakesides", "green camping areas", "fresh air and trees"]'::jsonb, 'beginner', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-10-part2-cue', 'Topic 10: Customer Service & Shopping (Dịch Vụ Khách Hàng & Mua Sắm)', 'fa-headset', 'part2', 1, 'Describe a time when you made a complaint and were satisfied with the result', 'I would like to talk about a time when I made a complaint about an online order and was very satisfied with the result. This happened about two months ago when I bought a pair of wireless headphones from an online store. When the package arrived, I opened it and tested the headphones, but the left side did not work at all. I felt quite disappointed because I needed them for my online English classes. Immediately, I called the store''s customer service hotline to report the problem. The staff member who answered my call was very polite, patient, and helpful. She apologized for the mistake and promised to send me a brand-new pair for free the very next day. They also gave me a 20% discount voucher for my next order as an apology. I was really happy with this result because they solved my problem quickly and respected their customers.', '{"bullets": ["When it happened", "Who you complained it to", "What you complained about", "And explain why you were happy with the result"], "outline": [{"label": "When", "text": "About two months ago when I ordered wireless headphones online."}, {"label": "What complained", "text": "The left side of the headphones did not work at all."}, {"label": "Who complained to", "text": "Called customer service hotline -> polite and helpful staff."}, {"label": "Why happy", "text": "Apologized, sent free brand-new replacement next day + 20% discount voucher."}]}'::jsonb, 'intermediate', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-10-part3-q01', 'Topic 10: Customer Service & Shopping (Dịch Vụ Khách Hàng & Mua Sắm)', 'fa-headset', 'part3', 1, 'What is the best way to make a complaint?', 'I think the best way is to stay calm, be polite, and explain the problem clearly to the manager or customer service. If you shout or get angry, it is much harder to solve the issue.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-10-part3-q02', 'Topic 10: Customer Service & Shopping (Dịch Vụ Khách Hàng & Mua Sắm)', 'fa-headset', 'part3', 2, 'Is it important for companies to deal with complaints from customers?', 'Yes, it is extremely important. Handling complaints well helps companies keep their customers happy and trust the brand. Also, customer feedback helps businesses find their mistakes and improve their products.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
INSERT INTO public.prompts (slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active) VALUES ('topic-10-part3-q03', 'Topic 10: Customer Service & Shopping (Dịch Vụ Khách Hàng & Mua Sắm)', 'fa-headset', 'part3', 3, 'Do young people or old people complain more?', 'I think young people complain more, especially online, because they often shop on the internet and easily leave bad reviews if they are unhappy. Older people are usually more patient and prefer talking directly if there is a problem.', '[]'::jsonb, 'advanced', true)
ON CONFLICT (slug) DO UPDATE SET
    topic_name = EXCLUDED.topic_name,
    topic_icon = EXCLUDED.topic_icon,
    question_text = EXCLUDED.question_text,
    sample_answer = EXCLUDED.sample_answer,
    hints_json = EXCLUDED.hints_json,
    difficulty = EXCLUDED.difficulty,
    is_active = EXCLUDED.is_active;
