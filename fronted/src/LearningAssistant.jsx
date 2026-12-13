import { useState } from "react";

const suggestedQuestions = [
  "Help me make a study plan",
  "How should I revise?",
];

function createReply(question, unitName) {
  const prompt = question.toLowerCase();
  const topic = unitName ? ` for ${unitName}` : "";

  if (/\b(hello|hi|hey)\b/.test(prompt)) {
    return `Hi! I'm here to help you study${topic}. Ask me to explain a concept, plan a revision session, or practise a topic.`;
  }
  if (/\b(plan|schedule|organize|organise|study session)\b/.test(prompt)) {
    return `Try this focused 30-minute session${topic}:\n1. Spend 5 minutes recalling what you already know.\n2. Study one small section for 15 minutes and write down key ideas in your own words.\n3. Use the final 10 minutes to answer practice questions, then note what to revisit.\n\nTake a short break afterwards. What topic would you like to start with?`;
  }
  if (/\b(quiz|test|practice|practise|question|exam|revise|revision)\b/.test(prompt)) {
    return `For active revision${topic}, close your notes and try to explain the main ideas from memory. Then check your notes, correct any gaps, and repeat with a practice question. If you share a topic, I can help you make a few questions to work through.`;
  }
  if (/\b(archive|archives|records management|recordkeeping)\b/.test(prompt)) {
    return `A useful starting point${topic}: records document activities and decisions, while archives preserve records with continuing value. As you revise, compare how records are created, organised, retained, and eventually selected for preservation. Which part would you like to explore?`;
  }
  if (/\b(information retrieval|search|catalog|metadata|classification|knowledge organization|knowledge organisation)\b/.test(prompt)) {
    return `A helpful way to approach this${topic} is to connect three steps: describe information with useful terms, organise those terms consistently, and use them to retrieve relevant material. Try applying each step to one example from your course notes. Which term should we unpack first?`;
  }
  if (/\b(explain|understand|confused|difficult|what is|how does)\b/.test(prompt)) {
    return `Let's work through it${topic}. First, identify the key term or idea, then connect it to a practical example from information services, libraries, or records work. Share the specific concept or a short excerpt from your notes and I can help break it into simpler steps.`;
  }
  return `I can help you build a study plan, practise active recall, or break down an Information Science concept${topic}. Tell me the specific topic you're working on, and we'll take it one step at a time.`;
}

function LearningAssistant({ unitName = "" }) {
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");

  const sendQuestion = (value) => {
    const text = value.trim();
    if (!text) return;
    setMessages((current) => [
      ...current,
      { role: "user", text },
      { role: "assistant", text: createReply(text, unitName) },
    ]);
    setQuestion("");
  };

  return (
    <section className="assistant-card" aria-label="AI learning assistant">
      <div className="assistant-header">
        <span className="assistant-icon" aria-hidden="true">✦</span>
        <div>
          <h2>AI Learning Assistant</h2>
          <p>Study tips and course guidance</p>
        </div>
      </div>
      <div className="assistant-suggestions">
        {suggestedQuestions.map((suggestion) => (
          <button key={suggestion} onClick={() => sendQuestion(suggestion)}>
            {suggestion}
          </button>
        ))}
      </div>
      <div className="assistant-messages" aria-live="polite">
        {!messages.length && (
          <p className="assistant-message">
            Ask a question about your studies and I’ll help you find a next step.
          </p>
        )}
        {messages.map((message, index) => (
          <p className={`assistant-message ${message.role}`} key={`${index}-${message.role}`}>
            {message.text}
          </p>
        ))}
      </div>
      <form
        className="assistant-form"
        onSubmit={(event) => {
          event.preventDefault();
          sendQuestion(question);
        }}
      >
        <input
          aria-label="Ask the learning assistant"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Ask a study question..."
        />
        <button aria-label="Send question" type="submit">→</button>
      </form>
    </section>
  );
}

export default LearningAssistant;
