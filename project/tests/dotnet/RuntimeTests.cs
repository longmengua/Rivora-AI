using System.Net;
using LocalAI.Infrastructure.Storage;
using Xunit;

namespace LocalAI.Tests;

public sealed class RuntimeTests
{
    private CancellationToken TestCancellation => TestContext.Current.CancellationToken;

    [Fact]
    public async Task OllamaStreamsTextAndTerminalMetrics()
    {
        using var client = new OllamaClient(11534, new OllamaResponse("""
            {"message":{"content":"Part "},"done":false}
            {"message":{"content":"two"},"done":false}
            {"message":{"content":""},"done":true,"eval_count":2,"eval_duration":100}
            """));
        var chunks = new List<ChatChunk>();
        await foreach (var chunk in client.ChatAsync("test:model", [new("user", "Hello")], TestCancellation))
            chunks.Add(chunk);
        Assert.Equal("Part two", string.Concat(chunks.Select(chunk => chunk.Text)));
        Assert.True(chunks[^1].Done);
        Assert.Equal(2, chunks[^1].Tokens);
    }

    [Fact]
    public async Task OllamaReportsMidStreamFailure()
    {
        using var client = new OllamaClient(11534, new OllamaResponse("""
            {"message":{"content":"Incomplete"},"done":false}
            """));
        await Assert.ThrowsAsync<EndOfStreamException>(async () =>
        {
            await foreach (var _ in client.ChatAsync("test:model", [], TestCancellation)) { }
        });
    }

    [Fact]
    public async Task ConversationRestoresMessagesAndSession()
    {
        var directory = Directory.CreateTempSubdirectory("local-ai-history-");
        try
        {
            var store = new ConversationStore(directory.FullName);
            var conversation = new Conversation(Guid.NewGuid(), "test:model", directory.FullName, true) { ThreadId = "synthetic-thread" };
            conversation.Messages.Add(new("user", "First"));
            await store.SaveAsync(conversation);
            conversation.Messages.Add(new("assistant", "Next"));
            conversation.LastAgentRun = new("Done", true, [new("commandExecution", "completed", 0), new("commandExecution", "inProgress", null)]);
            await store.SaveAsync(conversation);
            var restored = Assert.Single(store.ReadAll(file => throw new InvalidDataException(file)));
            Assert.Equal(conversation.ThreadId, restored.ThreadId);
            Assert.Equal(conversation.Messages, restored.Messages);
            var evidence = Assert.IsType<AgentTurnEvidence>(restored.LastAgentRun);
            Assert.True(evidence.ObservedDiff);
            Assert.Equal(1, evidence.SuccessfulCommands);
            Assert.Equal(1, evidence.UnverifiedCommands);
        }
        finally { directory.Delete(recursive: true); }
    }

    private sealed class OllamaResponse(string body) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            Assert.Equal("/api/chat", request.RequestUri?.AbsolutePath);
            return Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK) { Content = new StringContent(body) });
        }
    }
}
