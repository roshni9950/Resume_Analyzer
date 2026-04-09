export default function QuestionsPanel({ questions }) {
  // Render the generated interview questions or a default placeholder message.
  return (
    <section className="panel questions-panel">
      <div className="panel-heading">
        <h2>Interview Questions</h2>
      </div>
      <ol className={`question-list ${questions.length ? "" : "empty-state"}`}>
        {questions.length
          ? questions.map((question, index) => <li key={`${question}-${index}`}>{question}</li>)
          : <li>Targeted interview questions will appear here after analysis.</li>}
      </ol>
    </section>
  );
}
